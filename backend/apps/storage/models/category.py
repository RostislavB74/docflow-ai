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
