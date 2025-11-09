from django.contrib import admin
from .models import VM

@admin.register(VM)
class VMAdmin(admin.ModelAdmin):
    list_display = ('user', 'name', 'status', 'vnc_port')
    list_filter = ('status',)
    search_fields = ('user__username', 'name')