# notification/urls.py
from django.urls import path
from .views import NotificationsView, UnreadCountView, MarkReadView, MarkAllReadView

urlpatterns = [
    path('notifications/', NotificationsView.as_view(), name='notifications'),
    path('notifications/unread-count/', UnreadCountView.as_view(), name='unread_count'),
    path('notifications/mark-read/<int:notification_id>/', MarkReadView.as_view(), name='mark_read'),
    path('notifications/mark-all-read/', MarkAllReadView.as_view(), name='mark_all_read'),
]