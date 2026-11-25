from django.contrib import admin
from unfold.admin import ModelAdmin
from apps.storage.models import StorageCategory, StorageSource


@admin.register(StorageCategory)
class StorageCategoryAdmin(ModelAdmin):
    list_display = ("name", "folder_name", "openwebui_collection_id")
    search_fields = ("name", "folder_name")


@admin.register(StorageSource)
class StorageSourceAdmin(ModelAdmin):
    list_display = ("name", "path", "default_confidential", "is_active", "created_at")
    list_filter = ("is_active", "default_confidential")
