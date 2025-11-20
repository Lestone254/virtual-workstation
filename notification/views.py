from django.shortcuts import render, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.http import HttpResponse
from .models import Notification

# Create your views here.
class NotificationsView(LoginRequiredMixin, View):
    def get(self, request):
        notifications = request.user.notifications.filter(is_read=False)[:5]  # Recent unread
        return render(request, 'notifications/dropdown.html', {'notifications': notifications})

class UnreadCountView(LoginRequiredMixin, View):
    def get(self, request):
        unread_count = request.user.notifications.filter(is_read=False).count()
        return render(request, 'notifications/unread_badge.html', {'unread_notifications': unread_count})

class MarkReadView(LoginRequiredMixin, View):
    def post(self, request, notification_id):
        notification = get_object_or_404(Notification, id=notification_id, recipient=request.user)
        notification.is_read = True
        notification.save()
        return HttpResponse(status=200)  # Or refresh dropdown if needed

class MarkAllReadView(LoginRequiredMixin, View):
    def post(self, request):
        request.user.notifications.filter(is_read=False).update(is_read=True)
        return HttpResponse(status=200)