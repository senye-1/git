from django.urls import path

from . import views

app_name = 'sitecontent'

urlpatterns = [
    path('session/', views.session_info, name='session'),
    path('home-config/', views.home_config, name='home-config'),
    path('home-config/import-legacy/', views.import_legacy_home_config, name='home-config-import-legacy'),
    path('sensor-matrix/', views.sensor_matrix, name='sensor-matrix'),
    path('products/', views.products, name='products'),
    path('products/import-legacy/', views.import_legacy_products, name='products-import-legacy'),
    path('products/<str:key>/', views.product_detail, name='product-detail'),
    path('parts/', views.parts, name='parts'),
    path('parts/import-legacy/', views.import_legacy_parts, name='parts-import-legacy'),
    path('parts/<str:key>/', views.part_detail, name='part-detail'),
]
