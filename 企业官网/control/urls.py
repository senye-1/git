from django.urls import path

from . import views

app_name = 'control'

urlpatterns = [
    path('logs/', views.control_logs, name='logs'),
    path('devices/', views.control_devices, name='devices'),
    path('devices/<str:device_key>/', views.control_device_detail, name='device-detail'),
]
