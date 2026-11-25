from django.core.management.base import BaseCommand
from django.conf import settings
from apps.storage.models import StorageCategory
from apps.storage.services import ensure_storage_directories


class Command(BaseCommand):
    help = "Ініціалізує директорії сховища та базові категорії з .env"

    def handle(self, *args, **options):
        ensure_storage_directories()
        for folder in settings.STORAGE_CATEGORIES:
            StorageCategory.objects.get_or_create(
                folder_name=folder,
                defaults={"name": folder.split("_", 1)[-1].replace("_", " ")},
            )
        self.stdout.write(self.style.SUCCESS(f"Storage initialized at {settings.BASE_STORAGE_DIR}"))
