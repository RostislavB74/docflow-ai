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
