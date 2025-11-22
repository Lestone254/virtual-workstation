# vms/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('admin-panel/', views.admin_panel, name='admin_panel'),
    path('vm/<int:pk>/<str:action>/', views.vm_action, name='vm_action'),
    path('admin/vm/<int:pk>/<str:action>/', views.admin_vm_action, name='admin_vm_action'),
    path('console/<int:vnc_port>/', views.console_view, name='console'),
    path('my-vms/', views.my_vms_view, name='my_vms'),
]