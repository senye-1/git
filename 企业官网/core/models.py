from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Feedback(models.Model):
    """意见反馈。对应 SQLite 数据表 yi-jian，字段顺序：称呼、联系方式、反馈类型、满意度、反馈说明。

    后台菜单显示为：一级「反馈表单」→ 二级「反馈列表」。
    """

    TYPE_CHOICES = [
        ('功能建议', '功能建议'),
        ('使用问题', '使用问题'),
        ('数据准确度', '数据准确度'),
        ('商务合作', '商务合作'),
        ('其他', '其他'),
    ]

    SATISFACTION_CHOICES = [
        (1, '很不满意'),
        (2, '不太满意'),
        (3, '一般'),
        (4, '比较满意'),
        (5, '非常满意'),
    ]

    name = models.CharField('称呼', max_length=50, db_column='称呼')
    contact = models.CharField('联系方式', max_length=100, db_column='联系方式')
    feedback_type = models.CharField(
        '反馈类型',
        max_length=20,
        choices=TYPE_CHOICES,
        default='功能建议',
        db_column='反馈类型',
    )
    satisfaction = models.PositiveSmallIntegerField(
        '满意度',
        choices=SATISFACTION_CHOICES,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        db_column='满意度',
    )
    content = models.TextField('反馈说明', db_column='反馈说明')

    class Meta:
        db_table = 'yi-jian'
        verbose_name = '反馈列表'
        verbose_name_plural = '反馈列表'
        ordering = ['-id']

    def __str__(self):
        return f'{self.name}（{self.feedback_type}）'


class FeedbackOverview(Feedback):
    """代理模型：不新建数据表，复用 yi-jian，用于后台「数据概览」菜单页。"""

    class Meta:
        proxy = True
        verbose_name = '数据概览'
        verbose_name_plural = '数据概览'
