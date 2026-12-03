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
