import json

from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods

from .models import ControlLog, DeviceState

DEFAULT_LIMIT = 8
MAX_LIMIT = 100
MAX_BATCH = 10
MAX_TEXT_LENGTH = ControlLog._meta.get_field('text').max_length


def _json(payload, status=200):
    return JsonResponse(payload, status=status, json_dumps_params={'ensure_ascii': False})


def _error(message, status=400):
    return _json({'ok': False, 'error': message}, status=status)


def _parse_json(request):
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError('请求数据格式不正确')
    if not isinstance(payload, dict):
        raise ValueError('请求数据格式不正确')
    return payload


def _log_payload(log):
    created = timezone.localtime(log.created_at)
    return {
        'id': log.pk,
        'time': created.strftime('%H:%M'),
        'text': log.text,
        'type': log.log_type,
        'createdAt': created.isoformat(),
    }


def _device_payload(device):
    return {
        'id': device.device_key,
        'on': device.is_on,
        'updatedAt': timezone.localtime(device.updated_at).isoformat(),
    }


def _parse_limit(raw):
    if raw in (None, ''):
        return DEFAULT_LIMIT
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValueError('日志数量必须为整数')
    if value < 1 or value > MAX_LIMIT:
        raise ValueError(f'日志数量范围为 1–{MAX_LIMIT}')
    return value


def _clean_log_item(item):
    if not isinstance(item, dict):
        raise ValueError('日志数据格式不正确')
    text = item.get('text')
    if not isinstance(text, str) or not text.strip():
        raise ValueError('日志内容不能为空')
    text = text.strip()
    if len(text) > MAX_TEXT_LENGTH:
        raise ValueError(f'日志内容不能超过 {MAX_TEXT_LENGTH} 个字')
    log_type = item.get('type') or ControlLog.LogType.MANUAL
    if log_type not in ControlLog.LogType.values:
        raise ValueError('日志类型不正确')
    return {'text': text, 'log_type': log_type}


def _clean_log_payload(payload):
    raw_items = payload.get('items') if 'items' in payload else [payload]
    if not isinstance(raw_items, list):
        raise ValueError('日志数据格式不正确')
    if not raw_items:
        raise ValueError('请至少提供一条日志')
    if len(raw_items) > MAX_BATCH:
        raise ValueError(f'一次最多提交 {MAX_BATCH} 条日志')
    return [_clean_log_item(item) for item in raw_items]


@ensure_csrf_cookie
@require_http_methods(['GET', 'POST'])
def control_logs(request):
    if request.method == 'GET':
        try:
            limit = _parse_limit(request.GET.get('limit'))
        except ValueError as exc:
            return _error(str(exc))
        queryset = ControlLog.objects.all()
        items = [_log_payload(log) for log in queryset[:limit]]
        return _json({'ok': True, 'items': items, 'total': queryset.count()})

    try:
        entries = _clean_log_payload(_parse_json(request))
    except ValueError as exc:
        return _error(str(exc))

    with transaction.atomic():
        created = [ControlLog.objects.create(**entry) for entry in entries]
    created.reverse()
    return _json(
        {'ok': True, 'items': [_log_payload(log) for log in created]},
        status=201,
    )


@ensure_csrf_cookie
@require_http_methods(['GET'])
def control_devices(request):
    devices = DeviceState.objects.all()
    return _json({
        'ok': True,
        'items': [_device_payload(device) for device in devices],
        'total': devices.count(),
    })


@require_http_methods(['PUT'])
def control_device_detail(request, device_key):
    try:
        payload = _parse_json(request)
    except ValueError as exc:
        return _error(str(exc))
    if 'on' not in payload or not isinstance(payload['on'], bool):
        return _error('设备状态必须为布尔值')

    with transaction.atomic():
        try:
            device = DeviceState.objects.select_for_update().get(device_key=device_key)
        except DeviceState.DoesNotExist:
            return _error('设备不存在', status=404)

        desired = payload['on']
        changed = device.is_on != desired
        log = None
        if changed:
            device.is_on = desired
            device.save(update_fields=['is_on', 'updated_at'])
            log = ControlLog.objects.create(
                log_type=ControlLog.LogType.MANUAL,
                text=f'{device.name}已{"开启" if desired else "关闭"}',
            )

    return _json({
        'ok': True,
        'item': _device_payload(device),
        'changed': changed,
        'log': _log_payload(log) if log else None,
    })
