from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def write_file(rel_path: str, content: str) -> None:
    target = PROJECT_ROOT / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))


def main() -> None:
    print("[1/2] Populating apps/storage (models, services, commands, admin)...")

    write_file(
        "apps/storage/models/category.py",
        """
from django.db import models


class StorageCategory(models.Model):
    name = models.CharField("Назва категорії", max_length=150)
    folder_name = models.CharField("Підпапка у Storage", max_length=100, unique=True)
    openwebui_collection_id = models.CharField("ID колекції Open WebUI", max_length=100, blank=True)
    description = models.TextField("Опис категорії", blank=True)

    class Meta:
        verbose_name = "Категорія сховища"
        verbose_name_plural = "Категорії сховища"
        ordering = ["folder_name"]

    def __str__(self):
        return f"{self.name} ({self.folder_name})"
""",
    )

    write_file(
        "apps/storage/models/source.py",
        """
from django.db import models


class StorageSource(models.Model):
    name = models.CharField("Назва джерела / сервера", max_length=150)
    path = models.CharField("Шлях до папки (мережевий або локальний)", max_length=500)
    is_active = models.BooleanField("Активне для сканування", default=True)
    default_confidential = models.BooleanField("Гриф ДСК за замовчуванням", default=True)
    created_at = models.DateTimeField("Дата додавання", auto_now_add=True)

    class Meta:
        verbose_name = "Джерело документів"
        verbose_name_plural = "Джерела документів"

    def __str__(self):
        return f"{self.name} -> {self.path}"
""",
    )

    write_file(
        "apps/storage/models/__init__.py",
        """
from .category import StorageCategory
from .source import StorageSource

__all__ = ["StorageCategory", "StorageSource"]
""",
    )

    write_file(
        "apps/storage/services/workspace.py",
        """
import os
import shutil
from pathlib import Path
from django.conf import settings


def ensure_storage_directories() -> None:
    for directory in [
        settings.BASE_STORAGE_DIR,
        settings.INBOX_DIR,
        settings.VERIFIED_STORAGE_DIR,
        settings.ARCHIVE_DIR,
        settings.TEMP_DIR,
    ]:
        os.makedirs(directory, exist_ok=True)

    for cat in settings.STORAGE_CATEGORIES:
        os.makedirs(settings.VERIFIED_STORAGE_DIR / cat, exist_ok=True)


def move_to_verified(content: str, filename: str, subfolder: str) -> Path:
    target_dir = settings.VERIFIED_STORAGE_DIR / subfolder
    target_dir.mkdir(parents=True, exist_ok=True)
    out_path = target_dir / filename
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)
    return out_path


def archive_source_file(source_path: str) -> str:
    src = Path(source_path)
    if src.exists() and settings.POST_APPROVE_ACTION == "move_to_archive":
        dst = settings.ARCHIVE_DIR / src.name
        shutil.move(str(src), str(dst))
        return str(dst)
    return source_path
""",
    )

    write_file(
        "apps/storage/services/__init__.py",
        """
from .workspace import archive_source_file, ensure_storage_directories, move_to_verified

__all__ = ["ensure_storage_directories", "move_to_verified", "archive_source_file"]
""",
    )

    write_file(
        "apps/storage/apps.py",
        """
from django.apps import AppConfig
from apps.storage.services import ensure_storage_directories


class StorageConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.storage"
    verbose_name = "Сховища та мережеві джерела"

    def ready(self):
        ensure_storage_directories()
""",
    )

    write_file(
        "apps/storage/management/commands/init_workspace.py",
        """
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
""",
    )

    write_file(
        "apps/storage/admin/storage_admin.py",
        """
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
""",
    )

    write_file(
        "apps/storage/admin/__init__.py",
        """
from .storage_admin import StorageCategoryAdmin, StorageSourceAdmin

__all__ = ["StorageCategoryAdmin", "StorageSourceAdmin"]
""",
    )

    print("[2/2] Populating apps/documents (models, serializers, translation)...")
    write_file(
        "apps/documents/models/tag.py",
        """
from django.db import models


class Tag(models.Model):
    name = models.CharField("Тег", max_length=80, unique=True)

    class Meta:
        verbose_name = "Тег"
        verbose_name_plural = "Теги"
        ordering = ["name"]

    def __str__(self):
        return self.name
""",
    )

    write_file(
        "apps/documents/models/document.py",
        """
from django.conf import settings
from django.db import models
from apps.storage.models import StorageCategory, StorageSource
from .tag import Tag


class Document(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Новий (у черзі)"
        PROCESSING = "processing", "В обробці ШІ"
        PENDING_REVIEW = "pending_review", "Очікує перевірки"
        APPROVED = "approved", "Затверджено та в базі"
        REJECTED = "rejected", "Відхилено"
        ERROR = "error", "Помилка обробки"

    class SecurityLevel(models.TextChoices):
        CONFIDENTIAL = "confidential", "ДСК (Тільки локальна Ollama)"
        PUBLIC = "public", "Публічний (Дозволено хмарні ШІ)"

    title = models.CharField("Назва документа", max_length=255)
    inventory_code = models.CharField("Інвентарний / серійний код", max_length=100, blank=True)
    security_level = models.CharField(
        "Гриф секретності",
        max_length=20,
        choices=SecurityLevel.choices,
        default=SecurityLevel.CONFIDENTIAL,
        db_index=True,
    )
    status = models.CharField(
        "Статус модерації",
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
        db_index=True,
    )
    category = models.ForeignKey(
        StorageCategory, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Категорія"
    )
    source = models.ForeignKey(
        StorageSource, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Джерело"
    )
    tags = models.ManyToManyField(Tag, blank=True, verbose_name="Теги")

    source_path = models.CharField("Вихідний шлях файлу", max_length=500, blank=True)
    uploaded_file = models.FileField("Файл (ручне завантаження)", upload_to="uploads/%Y/%m/", blank=True, null=True)
    verified_storage_path = models.CharField("Шлях у Verified Storage", max_length=500, blank=True)
    file_hash = models.CharField("SHA-256 хеш", max_length=64, unique=True, blank=True, null=True)

    summary = models.TextField("Коротка анотація", blank=True)
    extracted_text = models.TextField("Розпізнаний текст та описи схем", blank=True)
    ai_provider_used = models.CharField("Використаний ШІ-провайдер", max_length=100, blank=True)
    openwebui_file_id = models.CharField("ID файлу в Open WebUI", max_length=100, blank=True)
    processing_log = models.TextField("Лог обробки", blank=True)

    moderated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Модератор"
    )
    created_at = models.DateTimeField("Створено", auto_now_add=True)
    updated_at = models.DateTimeField("Оновлено", auto_now=True)

    class Meta:
        verbose_name = "Документ"
        verbose_name_plural = "Документи"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} [{self.get_status_display()}]"
""",
    )

    write_file(
        "apps/documents/models/__init__.py",
        """
from .document import Document
from .tag import Tag

__all__ = ["Document", "Tag"]
""",
    )

    write_file(
        "apps/documents/serializers/document_serializer.py",
        """
from rest_framework import serializers
from apps.documents.models import Document


class DocumentSerializer(serializers.ModelSerializer):
    tags = serializers.SlugRelatedField(many=True, read_only=True, slug_field="name")

    class Meta:
        model = Document
        fields = [
            "id", "title", "inventory_code", "security_level", "status",
            "category", "tags", "summary", "ai_provider_used", "created_at",
        ]
""",
    )

    write_file(
        "apps/documents/serializers/__init__.py",
        """
from .document_serializer import DocumentSerializer

__all__ = ["DocumentSerializer"]
""",
    )

    write_file(
        "apps/documents/translation.py",
        """
from modeltranslation.translator import TranslationOptions, register
from apps.documents.models import Document


@register(Document)
class DocumentTranslationOptions(TranslationOptions):
    fields = ("title", "summary")
""",
    )

    print("Done! apps/storage and apps/documents populated successfully.")


if __name__ == "__main__":
    main()
