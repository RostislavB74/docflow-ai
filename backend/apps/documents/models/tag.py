from django.db import models


class Tag(models.Model):
    name = models.CharField("Тег", max_length=80, unique=True)

    class Meta:
        verbose_name = "Тег"
        verbose_name_plural = "Теги"
        ordering = ["name"]

    def __str__(self):
        return self.name
