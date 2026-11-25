from django.apps import AppConfig
from apps.storage.services import ensure_storage_directories


class StorageConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.storage"
    verbose_name = "Сховища та мережеві джерела"

    def ready(self):
        ensure_storage_directories()
