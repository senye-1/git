from django.contrib import admin

from .models import HomeConfig, Part, Product, SensorMatrixItem


@admin.register(HomeConfig)
class HomeConfigAdmin(admin.ModelAdmin):
    list_display = ('crop', 'bed_count', 'growth_start_date', 'updated_at')
    fields = ('crop', 'bed_count', 'growth_start_date', 'updated_at')
    readonly_fields = ('updated_at',)

    def has_add_permission(self, request):
        return super().has_add_permission(request) and not HomeConfig.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'tag', 'sort_order', 'updated_at')
    list_filter = ('cat_key',)
    search_fields = ('name', 'summary', 'tag')
    readonly_fields = ('key', 'created_at', 'updated_at')
    fields = (
        'key',
        'name',
        'cat_key',
        'icon',
        'tag',
        'summary',
        'features',
        'points',
        'sort_order',
        'created_at',
        'updated_at',
    )

    @admin.display(description='分类', ordering='cat_key')
    def category(self, obj):
        return obj.get_cat_key_display()


@admin.register(SensorMatrixItem)
class SensorMatrixItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'value', 'state', 'level', 'icon', 'sort_order', 'updated_at')
    list_filter = ('state', 'tone')
    search_fields = ('name', 'value', 'state')
    readonly_fields = ('created_at', 'updated_at')
    fields = (
        'name',
        'value',
        'level',
        'icon',
        'state',
        'tone',
        'sort_order',
        'created_at',
        'updated_at',
    )


@admin.register(Part)
class PartAdmin(admin.ModelAdmin):
    list_display = ('name', 'model', 'category', 'sort_order', 'updated_at')
    list_filter = ('cat',)
    search_fields = ('name', 'model')
    readonly_fields = ('key', 'created_at', 'updated_at')
    fields = (
        'key',
        'name',
        'model',
        'cat',
        'icon',
        'specs',
        'sort_order',
        'created_at',
        'updated_at',
    )

    @admin.display(description='分类', ordering='cat')
    def category(self, obj):
        return obj.get_cat_display()
