from django.contrib import admin
from django.db.models import Avg, Count
from django.template.response import TemplateResponse
from django.urls import reverse

from .models import Feedback, FeedbackOverview


@admin.register(FeedbackOverview)
class FeedbackOverviewAdmin(admin.ModelAdmin):
    """后台二级菜单「数据概览」：实时统计 yi-jian 表中的真实数据。"""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        queryset = Feedback.objects.all()
        total = queryset.count()
        average = queryset.aggregate(value=Avg('satisfaction'))['value']
        average = round(average, 1) if average is not None else 0
        positive = queryset.filter(satisfaction__gte=4).count()
        positive_rate = round(positive * 100 / total, 1) if total else 0

        type_counts = {
            row['feedback_type']: row['count']
            for row in queryset.values('feedback_type').annotate(count=Count('id'))
        }
        type_rows = []
        for value, label in Feedback.TYPE_CHOICES:
            count = type_counts.pop(value, 0)
            type_rows.append({
                'label': label,
                'count': count,
                'percent': round(count * 100 / total, 1) if total else 0,
            })
        # 兼容通过手工导入等方式写入的未知类型
        for value, count in type_counts.items():
            type_rows.append({
                'label': value,
                'count': count,
                'percent': round(count * 100 / total, 1) if total else 0,
            })

        score_counts = {
            row['satisfaction']: row['count']
            for row in queryset.values('satisfaction').annotate(count=Count('id'))
        }
        rating_rows = []
        for score, label in sorted(Feedback.SATISFACTION_CHOICES, key=lambda item: item[0], reverse=True):
            count = score_counts.get(score, 0)
            rating_rows.append({
                'score': score,
                'label': label,
                'count': count,
                'percent': round(count * 100 / total, 1) if total else 0,
            })

        context = {
            **self.admin_site.each_context(request),
            'title': '数据概览',
            'opts': self.model._meta,
            'total': total,
            'avg_rating': average,
            'positive_rate': positive_rate,
            'type_coverage': sum(1 for row in type_rows if row['count'] > 0),
            'type_rows': type_rows,
            'rating_rows': rating_rows,
            'recent': list(queryset[:10]),
            'feedback_changelist_url': reverse('admin:core_feedback_changelist'),
            'feedback_add_url': reverse('admin:core_feedback_add'),
        }
        if extra_context:
            context.update(extra_context)
        return TemplateResponse(request, 'admin/core/feedback_overview.html', context)


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'contact', 'feedback_type', 'satisfaction_display', 'content_display')
    list_filter = ('feedback_type', 'satisfaction')
    search_fields = ('name', 'contact', 'content')
    list_per_page = 20

    @admin.display(description='满意度', ordering='satisfaction')
    def satisfaction_display(self, obj):
        return f"{'★' * obj.satisfaction}{'☆' * (5 - obj.satisfaction)}（{obj.satisfaction}）"

    @admin.display(description='反馈说明')
    def content_display(self, obj):
        return obj.content
