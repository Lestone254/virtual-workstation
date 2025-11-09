from django.db import models
from django.contrib.auth.models import User

class VM(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100, unique=True)
    vnc_port = models.IntegerField(unique=True)
    disk_path = models.CharField(max_length=255, blank=True, null=True)  # new
    status = models.CharField(max_length=10, default='off')  # off, running
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.name}"