from django.db import models
from django.utils import timezone


class ControlLog(models.Model):
    """控制页面的操作与告警日志。"""

    class LogType(models.TextChoices):
        AUTO = 'auto', '自动'
        MANUAL = 'manual', '手动'
        WARN = 'warn', '告警'
        INFO = 'info', '提示'

    log_type = models.CharField('类型', max_length=12, choices=LogType.choices, default=LogType.MANUAL)
    text = models.CharField('内容', max_length=200)
    created_at = models.DateTimeField('记录时间', default=timezone.now)

    class Meta:
        verbose_name = '控制日志'
        verbose_name_plural = '控制日志'
        ordering = ['-created_at', '-id']

    def __str__(self):
        return self.text


class DeviceState(models.Model):
    """控制页执行设备的手动开关状态。"""

    class Device(models.TextChoices):
        LIGHT = 'light', '补光灯组'
        FAN = 'fan', '循环风机'
        HUMID = 'humid', '加湿泵'
        FERT = 'fert', '水肥泵'
        SHADE = 'shade', '遮阳帘'

    device_key = models.CharField('设备标识', max_length=20, choices=Device.choices, unique=True)
    name = models.CharField('设备名称', max_length=40)
    is_on = models.BooleanField('开启', default=False)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '设备状态'
        verbose_name_plural = '设备状态'
        ordering = ['id']

    def __str__(self):
        return f"{self.name}（{'开启' if self.is_on else '关闭'}）"
