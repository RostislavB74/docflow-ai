from django.db import models
from .document import Document


class DocumentPage(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="pages", verbose_name="Документ")
    page_number = models.PositiveIntegerField("Номер сторінки")
    has_scheme = models.BooleanField("Містить схему / фото", default=False)
    scheme_image = models.ImageField("Зображення сторінки / схеми", upload_to="schemes/%Y/%m/", blank=True, null=True)
    extracted_text = models.TextField("Текст сторінки", blank=True)
    vision_description = models.TextField("Опис схеми (ШІ)", blank=True)

    class Meta:
        verbose_name = "Сторінка / Схема документа"
        verbose_name_plural = "Сторінки та схеми документів"
        ordering = ["document", "page_number"]
        unique_together = ("document", "page_number")

    def __str__(self):
        return f"{self.document.title} — стор. {self.page_number}"
