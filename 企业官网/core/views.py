import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import Feedback


def home(request):
    """首页基础信息接口，供 Vue 前台调用。"""
    return JsonResponse({
        'site_name': '企业官网',
        'slogan': '专业 · 创新 · 值得信赖',
    })


@csrf_exempt
@require_POST
def submit_feedback(request):
    """接收前端意见反馈，写入 SQLite 表 yi-jian，并触发 CSV 自动导出。"""
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({'ok': False, 'error': '请求数据格式不正确'}, status=400, json_dumps_params={'ensure_ascii': False})

    if not isinstance(payload, dict):
        return JsonResponse({'ok': False, 'error': '请求数据格式不正确'}, status=400, json_dumps_params={'ensure_ascii': False})

    name = str(payload.get('name') or '').strip()
    contact = str(payload.get('contact') or '').strip()
    feedback_type = str(payload.get('feedback_type') or '').strip()
    content = str(payload.get('content') or '').strip()
    raw_satisfaction = payload.get('satisfaction')

    errors = []
    if not name:
        errors.append('请填写称呼')
    elif len(name) > 50:
        errors.append('称呼不能超过 50 个字')
    if not contact:
        errors.append('请填写联系方式')
    elif len(contact) > 100:
        errors.append('联系方式不能超过 100 个字')
    if feedback_type not in dict(Feedback.TYPE_CHOICES):
        errors.append('反馈类型不正确')
    try:
        if isinstance(raw_satisfaction, bool):
            raise ValueError
        satisfaction = int(raw_satisfaction)
    except (TypeError, ValueError):
        satisfaction = None
        errors.append('满意度应为 1–5 的整数')
    if satisfaction is not None and not 1 <= satisfaction <= 5:
        errors.append('满意度应为 1–5 的整数')
    if not content:
        errors.append('请填写反馈说明')
    elif len(content) > 500:
        errors.append('反馈说明不能超过 500 个字')

    if errors:
        return JsonResponse({'ok': False, 'error': '；'.join(errors)}, status=400, json_dumps_params={'ensure_ascii': False})

    feedback = Feedback.objects.create(
        name=name,
        contact=contact,
        feedback_type=feedback_type,
        satisfaction=satisfaction,
        content=content,
    )
    return JsonResponse(
        {'ok': True, 'id': feedback.id, 'ticket': f'FB-{feedback.id:06d}'},
        status=201,
        json_dumps_params={'ensure_ascii': False},
    )
