import json
import uuid
from datetime import date

from django.db import transaction
from django.db.models import Min
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods, require_POST

from .defaults import DEFAULT_HOME_CONFIG, DEFAULT_PARTS, DEFAULT_PRODUCTS
from .models import HomeConfig, Part, Product, SensorMatrixItem

PRODUCT_FIELDS = ('key', 'name', 'cat_key', 'icon', 'tag', 'summary', 'features', 'points', 'sort_order')
PART_FIELDS = ('key', 'name', 'model', 'cat', 'icon', 'specs', 'sort_order')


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


def _permission_denied(request, *perms):
    user = request.user
    if not user.is_authenticated:
        return _error('请先登录后台管理员账号', status=403)
    if not user.is_staff or not all(user.has_perm(perm) for perm in perms):
        return _error('没有权限执行此操作', status=403)
    return None


def _edit_permissions(user):
    if not user.is_authenticated or not user.is_staff:
        return {'home': False, 'products': False, 'parts': False}
    return {
        'home': user.has_perm('sitecontent.change_homeconfig'),
        'products': all(
            user.has_perm(perm)
            for perm in (
                'sitecontent.add_product',
                'sitecontent.change_product',
                'sitecontent.delete_product',
            )
        ),
        'parts': all(
            user.has_perm(perm)
            for perm in (
                'sitecontent.add_part',
                'sitecontent.change_part',
                'sitecontent.delete_part',
            )
        ),
    }


@ensure_csrf_cookie
@require_http_methods(['GET'])
def session_info(request):
    """返回当前后台登录状态与各内容区域的可编辑权限。"""
    user = request.user
    authenticated = user.is_authenticated
    return _json({
        'ok': True,
        'authenticated': authenticated,
        'username': user.get_username() if authenticated else '',
        'is_staff': bool(authenticated and user.is_staff),
        'can_edit': _edit_permissions(user),
    })


# ---------- 首页配置 ----------

def _get_home_config():
    config, _ = HomeConfig.objects.get_or_create(pk=1, defaults=DEFAULT_HOME_CONFIG.copy())
    return config


def _home_payload(config):
    return {
        'crop': config.crop,
        'bedCount': config.bed_count,
        'growthStartDate': config.growth_start_date.isoformat(),
    }


def _home_is_default(config):
    return (
        config.crop == DEFAULT_HOME_CONFIG['crop']
        and config.bed_count == DEFAULT_HOME_CONFIG['bed_count']
    )


def _normalize_home_config(payload):
    crop = str(payload.get('crop') or '').strip()
    if not crop:
        raise ValueError('请填写当前培育的苗种名称')
    if len(crop) > 20:
        raise ValueError('苗种名称不能超过 20 个字')

    raw_count = payload.get('bedCount')
    if isinstance(raw_count, bool) or (isinstance(raw_count, float) and not raw_count.is_integer()):
        raise ValueError('在监苗床数量请输入 1–9999 之间的整数')
    try:
        count = int(raw_count)
    except (TypeError, ValueError):
        raise ValueError('在监苗床数量请输入 1–9999 之间的整数')
    if count < 1 or count > 9999:
        raise ValueError('在监苗床数量请输入 1–9999 之间的整数')
    return crop, count


def _normalize_growth_start_date(raw):
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError('请选择播种日期')
    try:
        start_date = date.fromisoformat(raw.strip())
    except (TypeError, ValueError):
        raise ValueError('播种日期格式不正确，应为 YYYY-MM-DD')
    if start_date > timezone.localdate():
        raise ValueError('播种日期不能晚于今天')
    return start_date


@ensure_csrf_cookie
@require_http_methods(['GET', 'PUT'])
def home_config(request):
    config = _get_home_config()
    if request.method == 'GET':
        return _json({'ok': True, **_home_payload(config)})

    denied = _permission_denied(request, 'sitecontent.change_homeconfig')
    if denied:
        return denied
    try:
        payload = _parse_json(request)
        crop, count = _normalize_home_config(payload)
        growth_start_date = config.growth_start_date
        if 'growthStartDate' in payload:
            growth_start_date = _normalize_growth_start_date(payload.get('growthStartDate'))
    except ValueError as exc:
        return _error(str(exc))

    config.crop = crop
    config.bed_count = count
    config.growth_start_date = growth_start_date
    config.save()
    return _json({'ok': True, **_home_payload(config)})


@ensure_csrf_cookie
@require_POST
def import_legacy_home_config(request):
    """一次性导入旧版浏览器 localStorage 中的首页配置（仅当后台仍为默认值时）。"""
    config = _get_home_config()
    denied = _permission_denied(request, 'sitecontent.change_homeconfig')
    if denied:
        return denied
    if not _home_is_default(config):
        return _json({'ok': True, 'imported': False, **_home_payload(config)})
    try:
        payload = _parse_json(request)
        crop, count = _normalize_home_config(payload)
    except ValueError as exc:
        return _error(str(exc))
    config.crop = crop
    config.bed_count = count
    config.save()
    return _json({'ok': True, 'imported': True, **_home_payload(config)})


# ---------- 多模态感知矩阵 ----------

def _sensor_matrix_payload(item):
    return {
        'id': item.pk,
        'name': item.name,
        'value': item.value,
        'level': item.level,
        'icon': item.icon,
        'state': item.state,
        'tone': item.tone,
    }


@ensure_csrf_cookie
@require_http_methods(['GET'])
def sensor_matrix(request):
    """首页多模态感知矩阵（只读，内容在 Django 后台维护）。"""
    items = list(SensorMatrixItem.objects.all())
    return _json({
        'ok': True,
        'items': [_sensor_matrix_payload(item) for item in items],
        'total': len(items),
    })


# ---------- 产品 ----------

def _product_payload(product):
    return {
        'id': product.key,
        'name': product.name,
        'category': product.get_cat_key_display(),
        'catKey': product.cat_key,
        'icon': product.icon,
        'tag': product.tag,
        'summary': product.summary,
        'features': product.features or [],
        'points': product.points or [],
    }


def _product_list():
    return [_product_payload(product) for product in Product.objects.order_by('sort_order', 'id')]


def _clean_features(raw):
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError('核心参数格式不正确')
    cleaned = []
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError('核心参数格式不正确')
        label = str(item.get('label') or '').strip()
        value = str(item.get('value') or '').strip()
        if label:
            cleaned.append({'label': label, 'value': value})
    return cleaned


def _clean_text_list(raw, label):
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError(f'{label}格式不正确')
    return [item.strip() for item in raw if isinstance(item, str) and item.strip()]


def _clean_product_data(payload, instance=None):
    if not isinstance(payload, dict):
        raise ValueError('产品数据格式不正确')

    name = str(payload.get('name', instance.name if instance else None) or '').strip()
    if not name:
        raise ValueError('请填写产品名称')
    if len(name) > 40:
        raise ValueError('产品名称不能超过 40 个字')

    summary = str(payload.get('summary', instance.summary if instance else None) or '').strip()
    if not summary:
        raise ValueError('请填写产品简介')
    if len(summary) > 200:
        raise ValueError('产品简介不能超过 200 个字')

    cat_key = payload.get('catKey', instance.cat_key if instance else Product.CatKey.HARDWARE)
    if cat_key not in Product.CatKey.values:
        raise ValueError('产品分类不正确')

    icon = payload.get('icon', instance.icon if instance else Product.Icon.BOX)
    if icon not in Product.Icon.values:
        raise ValueError('产品图标不正确')

    tag = str(payload.get('tag', instance.tag if instance else '') or '').strip() or '产品'
    if len(tag) > 12:
        raise ValueError('产品标签不能超过 12 个字')

    features = _clean_features(payload.get('features', instance.features if instance else []))
    points = _clean_text_list(payload.get('points', instance.points if instance else []), '产品亮点')
    return {
        'name': name,
        'cat_key': cat_key,
        'icon': icon,
        'tag': tag,
        'summary': summary,
        'features': features,
        'points': points,
    }


def _product_collection(items):
    if not isinstance(items, list):
        raise ValueError('产品数据格式不正确')
    cleaned = []
    seen_keys = set()
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise ValueError('产品数据格式不正确')
        data = _clean_product_data(item)
        key = str(item.get('id') or '').strip() or f'product-{uuid.uuid4().hex[:12]}'
        if len(key) > 64:
            raise ValueError('产品标识不能超过 64 个字符')
        if key in seen_keys:
            raise ValueError('产品标识不能重复')
        seen_keys.add(key)
        data['key'] = key
        data['sort_order'] = index + 1
        cleaned.append(data)
    return cleaned


def _replace_products(items):
    with transaction.atomic():
        Product.objects.all().delete()
        for data in items:
            Product.objects.create(**data)


def _products_are_default():
    current = list(Product.objects.order_by('sort_order', 'id').values(*PRODUCT_FIELDS))
    if len(current) != len(DEFAULT_PRODUCTS):
        return False
    for row, expected in zip(current, DEFAULT_PRODUCTS):
        if any(row[field] != expected[field] for field in PRODUCT_FIELDS):
            return False
    return True


def _next_sort_order(model):
    lowest = model.objects.aggregate(value=Min('sort_order'))['value']
    return 0 if lowest is None else lowest - 1


@ensure_csrf_cookie
@require_http_methods(['GET', 'POST'])
def products(request):
    if request.method == 'GET':
        return _json({'ok': True, 'items': _product_list()})

    denied = _permission_denied(request, 'sitecontent.add_product')
    if denied:
        return denied
    try:
        data = _clean_product_data(_parse_json(request))
    except ValueError as exc:
        return _error(str(exc))

    product = Product.objects.create(sort_order=_next_sort_order(Product), **data)
    return _json({'ok': True, 'item': _product_payload(product)}, status=201)


@ensure_csrf_cookie
@require_POST
def import_legacy_products(request):
    """一次性导入旧版 localStorage 中的产品列表（仅当后台仍为默认值时）。"""
    denied = _permission_denied(
        request,
        'sitecontent.add_product',
        'sitecontent.change_product',
        'sitecontent.delete_product',
    )
    if denied:
        return denied
    if not _products_are_default():
        return _json({'ok': True, 'imported': False, 'items': _product_list()})
    try:
        payload = _parse_json(request)
        items = payload.get('items')
        if not isinstance(items, list):
            raise ValueError('产品数据格式不正确')
        cleaned = _product_collection(items)
    except ValueError as exc:
        return _error(str(exc))
    _replace_products(cleaned)
    return _json({'ok': True, 'imported': True, 'items': _product_list()})


@ensure_csrf_cookie
@require_http_methods(['GET', 'PUT', 'PATCH', 'DELETE'])
def product_detail(request, key):
    try:
        product = Product.objects.get(key=key)
    except Product.DoesNotExist:
        return _error('产品不存在', status=404)

    if request.method == 'GET':
        return _json({'ok': True, 'item': _product_payload(product)})

    if request.method == 'DELETE':
        denied = _permission_denied(request, 'sitecontent.delete_product')
        if denied:
            return denied
        product.delete()
        return _json({'ok': True, 'id': key})

    denied = _permission_denied(request, 'sitecontent.change_product')
    if denied:
        return denied
    try:
        data = _clean_product_data(_parse_json(request), instance=product)
    except ValueError as exc:
        return _error(str(exc))
    for field, value in data.items():
        setattr(product, field, value)
    product.save()
    return _json({'ok': True, 'item': _product_payload(product)})


# ---------- 零件 ----------

def _part_payload(part):
    return {
        'id': part.key,
        'name': part.name,
        'model': part.model,
        'cat': part.cat,
        'icon': part.icon,
        'specs': part.specs or [],
    }


def _part_list():
    return [_part_payload(part) for part in Part.objects.order_by('sort_order', 'id')]


def _clean_part_data(payload, instance=None):
    if not isinstance(payload, dict):
        raise ValueError('零件数据格式不正确')

    name = str(payload.get('name', instance.name if instance else None) or '').strip()
    if not name:
        raise ValueError('请填写零件名称')
    if len(name) > 40:
        raise ValueError('零件名称不能超过 40 个字')

    model = str(payload.get('model', instance.model if instance else '—') or '').strip() or '—'
    if len(model) > 30:
        raise ValueError('零件型号不能超过 30 个字')

    cat = payload.get('cat', instance.cat if instance else Part.Cat.SENSOR)
    if cat not in Part.Cat.values:
        raise ValueError('零件分类不正确')

    icon = payload.get('icon', instance.icon if instance else Part.Icon.BOX)
    if icon not in Part.Icon.values:
        raise ValueError('零件图标不正确')

    specs = _clean_text_list(payload.get('specs', instance.specs if instance else []), '规格说明')
    return {
        'name': name,
        'model': model,
        'cat': cat,
        'icon': icon,
        'specs': specs,
    }


def _part_collection(items):
    if not isinstance(items, list):
        raise ValueError('零件数据格式不正确')
    cleaned = []
    seen_keys = set()
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise ValueError('零件数据格式不正确')
        data = _clean_part_data(item)
        key = str(item.get('id') or '').strip() or f'part-{uuid.uuid4().hex[:12]}'
        if len(key) > 64:
            raise ValueError('零件标识不能超过 64 个字符')
        if key in seen_keys:
            raise ValueError('零件标识不能重复')
        seen_keys.add(key)
        data['key'] = key
        data['sort_order'] = index + 1
        cleaned.append(data)
    return cleaned


def _replace_parts(items):
    with transaction.atomic():
        Part.objects.all().delete()
        for data in items:
            Part.objects.create(**data)


def _parts_are_default():
    current = list(Part.objects.order_by('sort_order', 'id').values(*PART_FIELDS))
    if len(current) != len(DEFAULT_PARTS):
        return False
    for row, expected in zip(current, DEFAULT_PARTS):
        if any(row[field] != expected[field] for field in PART_FIELDS):
            return False
    return True


@ensure_csrf_cookie
@require_http_methods(['GET', 'POST'])
def parts(request):
    if request.method == 'GET':
        return _json({'ok': True, 'items': _part_list()})

    denied = _permission_denied(request, 'sitecontent.add_part')
    if denied:
        return denied
    try:
        data = _clean_part_data(_parse_json(request))
    except ValueError as exc:
        return _error(str(exc))

    part = Part.objects.create(sort_order=_next_sort_order(Part), **data)
    return _json({'ok': True, 'item': _part_payload(part)}, status=201)


@ensure_csrf_cookie
@require_POST
def import_legacy_parts(request):
    """一次性导入旧版 localStorage 中的零件列表（仅当后台仍为默认值时）。"""
    denied = _permission_denied(
        request,
        'sitecontent.add_part',
        'sitecontent.change_part',
        'sitecontent.delete_part',
    )
    if denied:
        return denied
    if not _parts_are_default():
        return _json({'ok': True, 'imported': False, 'items': _part_list()})
    try:
        payload = _parse_json(request)
        items = payload.get('items')
        if not isinstance(items, list):
            raise ValueError('零件数据格式不正确')
        cleaned = _part_collection(items)
    except ValueError as exc:
        return _error(str(exc))
    _replace_parts(cleaned)
    return _json({'ok': True, 'imported': True, 'items': _part_list()})


@ensure_csrf_cookie
@require_http_methods(['GET', 'PUT', 'PATCH', 'DELETE'])
def part_detail(request, key):
    try:
        part = Part.objects.get(key=key)
    except Part.DoesNotExist:
        return _error('零件不存在', status=404)

    if request.method == 'GET':
        return _json({'ok': True, 'item': _part_payload(part)})

    if request.method == 'DELETE':
        denied = _permission_denied(request, 'sitecontent.delete_part')
        if denied:
            return denied
        part.delete()
        return _json({'ok': True, 'id': key})

    denied = _permission_denied(request, 'sitecontent.change_part')
    if denied:
        return denied
    try:
        data = _clean_part_data(_parse_json(request), instance=part)
    except ValueError as exc:
        return _error(str(exc))
    for field, value in data.items():
        setattr(part, field, value)
    part.save()
    return _json({'ok': True, 'item': _part_payload(part)})
