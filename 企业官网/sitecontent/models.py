import uuid
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


GROWTH_DEFAULT_DAY = 18


def default_growth_start_date():
    """新首页默认展示在生长周期的第 18 天，之后按日期自然推进。"""
    return timezone.localdate() - timedelta(days=GROWTH_DEFAULT_DAY - 1)


def validate_feature_list(value):
    """校验产品核心参数：[{label, value}, ...]。"""
    if not isinstance(value, list):
        raise ValidationError('核心参数必须为列表')
    for item in value:
        if not isinstance(item, dict):
            raise ValidationError('核心参数每一项必须为对象')
        label = item.get('label')
        value_text = item.get('value')
        if not isinstance(label, str) or not label.strip():
            raise ValidationError('核心参数必须包含非空的参数名')
        if value_text is not None and not isinstance(value_text, str):
            raise ValidationError('核心参数内容必须为文本')


def validate_string_list(value):
    """校验字符串列表（产品亮点、零件规格）。"""
    if not isinstance(value, list):
        raise ValidationError('必须为字符串列表')
    for item in value:
        if not isinstance(item, str):
            raise ValidationError('列表中的每一项都必须为文本')


class HomeConfig(models.Model):
    """首页可编辑配置（单例）。"""

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    crop = models.CharField('当前苗种', max_length=20, default='番茄苗')
    bed_count = models.PositiveIntegerField(
        '在监苗床数量',
        default=128,
        validators=[MinValueValidator(1), MaxValueValidator(9999)],
    )
    growth_start_date = models.DateField(
        '播种日期',
        default=default_growth_start_date,
        help_text='当前生长天数和生长阶段按播种日期与当天日期自动计算',
    )
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '首页配置'
        verbose_name_plural = '首页配置'

    def save(self, *args, **kwargs):
        self.id = 1
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.crop} · {self.bed_count} 张苗床'


class SensorMatrixItem(models.Model):
    """首页「多模态感知矩阵」中可编辑的一行。"""

    class Icon(models.TextChoices):
        CAMERA = 'camera', '相机 / 图像'
        SPARK = 'spark', '光谱 / 智能感知'
        TEMP = 'temp', '温度'
        DROP = 'drop', '湿度 / 水分'
        SUN = 'sun', '光照'
        FLASK = 'flask', '土壤 / 化学'
        WIND = 'wind', '空气 / 气体'
        LEAF = 'leaf', '幼苗 / 叶绿素'
        CPU = 'cpu', '设备 / 芯片'
        CHART = 'chart', '数据 / 指数'
        LAYERS = 'layers', '分层 / 结构'
        BOX = 'box', '通用模块'

    class Tone(models.TextChoices):
        ACCENT = 'chip-accent', '正常 / 主色'
        WARN = 'chip-warn', '提醒 / 注意'
        DANGER = 'chip-danger', '警示 / 异常'

    name = models.CharField('名称', max_length=40)
    value = models.CharField('数值 / 描述', max_length=40)
    level = models.PositiveSmallIntegerField(
        '进度条百分比',
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text='0–100，用于进度条长度',
    )
    icon = models.CharField('图标', max_length=20, choices=Icon.choices, default=Icon.SPARK)
    state = models.CharField('状态标签', max_length=10, default='正常')
    tone = models.CharField('状态颜色', max_length=20, choices=Tone.choices, default=Tone.ACCENT)
    sort_order = models.IntegerField('排序', default=0, help_text='数字越小越靠前')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '多模态感知矩阵项'
        verbose_name_plural = '多模态感知矩阵'
        ordering = ['sort_order', 'id']

    def __str__(self):
        return f'{self.name} · {self.value}'


class Product(models.Model):
    """官网展示产品。"""

    class CatKey(models.TextChoices):
        HARDWARE = 'hardware', '硬件终端'
        SOFTWARE = 'software', '软件平台'
        SOLUTION = 'solution', '整体方案'

    class Icon(models.TextChoices):
        CAMERA = 'camera', '相机 / 监测'
        CHART = 'chart', '数据分析'
        SHIELD = 'shield', '方案保障'
        CPU = 'cpu', '硬件控制'
        LAYERS = 'layers', '系统分层'
        SUN = 'sun', '光照 / 环境'
        LEAF = 'leaf', '育苗种植'
        BOX = 'box', '通用模块'

    key = models.CharField('标识', max_length=64, unique=True, blank=True, help_text='留空自动生成；用于前端识别')
    name = models.CharField('产品名称', max_length=40)
    cat_key = models.CharField('分类', max_length=20, choices=CatKey.choices, default=CatKey.HARDWARE)
    icon = models.CharField('图标', max_length=20, choices=Icon.choices, default=Icon.BOX)
    tag = models.CharField('标签', max_length=12, default='产品')
    summary = models.CharField('产品简介', max_length=200)
    features = models.JSONField('核心参数', default=list, validators=[validate_feature_list])
    points = models.JSONField('产品亮点', default=list, validators=[validate_string_list])
    sort_order = models.IntegerField('排序', default=0, help_text='数字越小越靠前')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '产品'
        verbose_name_plural = '产品'
        ordering = ['sort_order', 'id']

    def save(self, *args, **kwargs):
        if not self.key:
            self.key = f'product-{uuid.uuid4().hex[:12]}'
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Part(models.Model):
    """官网展示硬件零件。"""

    class Cat(models.TextChoices):
        SENSOR = 'sensor', '感知传感器'
        ACTUATOR = 'actuator', '执行部件'
        CONTROLLER = 'controller', '主控与采集'
        STRUCTURE = 'structure', '结构与配套'

    class Icon(models.TextChoices):
        CAMERA = 'camera', '相机 / 视觉'
        TEMP = 'temp', '温度'
        WIND = 'wind', '风 / 气体'
        SUN = 'sun', '光照'
        DROP = 'drop', '水分 / 湿度'
        CPU = 'cpu', '主控芯片'
        LAYERS = 'layers', '采集 / 结构'
        BOX = 'box', '支架 / 箱体'
        SPARK = 'spark', '电源 / 驱动'
        FLASK = 'flask', '水肥 / 化学'

    key = models.CharField('标识', max_length=64, unique=True, blank=True, help_text='留空自动生成；用于前端识别')
    name = models.CharField('零件名称', max_length=40)
    model = models.CharField('型号', max_length=30, default='—')
    cat = models.CharField('分类', max_length=20, choices=Cat.choices, default=Cat.SENSOR)
    icon = models.CharField('图标', max_length=20, choices=Icon.choices, default=Icon.BOX)
    specs = models.JSONField('规格说明', default=list, validators=[validate_string_list])
    sort_order = models.IntegerField('排序', default=0, help_text='数字越小越靠前')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '零件'
        verbose_name_plural = '零件'
        ordering = ['sort_order', 'id']

    def save(self, *args, **kwargs):
        if not self.key:
            self.key = f'part-{uuid.uuid4().hex[:12]}'
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name
