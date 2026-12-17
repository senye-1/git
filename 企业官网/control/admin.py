from django.contrib import admin

from .models import ControlLog, DeviceState


@admin.register(ControlLog)
class ControlLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'log_type', 'text')
    list_filter = ('log_type',)
    search_fields = ('text',)
    fields = ('created_at', 'log_type', 'text')
    readonly_fields = ('created_at', 'log_type', 'text')
    ordering = ('-created_at', '-id')

    def has_add_permission(self, request):
        return False


@admin.register(DeviceState)
class DeviceStateAdmin(admin.ModelAdmin):
    list_display = ('name', 'device_key', 'is_on', 'updated_at')
    list_filter = ('is_on',)
    search_fields = ('name', 'device_key')
    fields = ('device_key', 'name', 'is_on', 'updated_at')
    readonly_fields = ('device_key', 'name', 'is_on', 'updated_at')
    ordering = ('id',)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
