from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from unfold.admin import ModelAdmin
from apps.users.models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    list_display = ("username", "email", "role", "department", "can_approve_confidential", "is_staff")
    list_filter = ("role", "can_approve_confidential", "is_staff")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Повноваження DocFlow AI", {"fields": ("role", "department", "can_approve_confidential")}),
    )
