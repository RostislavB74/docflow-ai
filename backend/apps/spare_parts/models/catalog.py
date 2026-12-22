from django.db import models
from apps.documents.models import Document


class Department(models.Model):
    legacy_id = models.IntegerField("ID розділу (Access)", unique=True, null=True, blank=True)
    name = models.CharField("Розділ / Цех", max_length=255)

    class Meta:
        verbose_name = "Розділ виробництва"
        verbose_name_plural = "1. Розділи (Цехи)"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Manufacturer(models.Model):
    legacy_id = models.IntegerField("Код фірми (Access)", unique=True, null=True, blank=True)
    name = models.CharField("Фірма-виробник", max_length=100)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Розділ")

    class Meta:
        verbose_name = "Фірма-виробник"
        verbose_name_plural = "2. Фірми-виробники"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Equipment(models.Model):
    legacy_id = models.IntegerField("Код обладнання (Access)", unique=True, null=True, blank=True)
    equipment_type = models.CharField("Тип обладнання", max_length=80, blank=True)
    name = models.CharField("Найменування машини / лінії", max_length=120)
    manufacturer = models.ForeignKey(Manufacturer, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Фірма")

    class Meta:
        verbose_name = "Одиниця обладнання"
        verbose_name_plural = "3. Обладнання"
        ordering = ["name"]

    def __str__(self):
        return f"{self.equipment_type} {self.name}".strip()


class PartsCatalog(models.Model):
    legacy_id = models.IntegerField("Код каталогу (Access)", unique=True, null=True, blank=True)
    name = models.CharField("Назва каталогу", max_length=150)
    equipment = models.ForeignKey(Equipment, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Обладнання")
    document = models.ForeignKey(
        Document, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="PDF-мануал у базі знань"
    )

    class Meta:
        verbose_name = "Каталог запчастин"
        verbose_name_plural = "4. Каталоги запчастин"
        ordering = ["name"]

    def __str__(self):
        return self.name


class SparePart(models.Model):
    legacy_id = models.IntegerField("Номер запису (Access)", unique=True, null=True, blank=True)
    article = models.CharField("Каталожний код (Артикул)", max_length=64, db_index=True)
    table_code = models.CharField("Таблиця / Схема (Табл)", max_length=50, blank=True)
    position_code = models.CharField("Позиція на схемі (Поз)", max_length=30, blank=True)
    name = models.CharField("Найменування деталі", max_length=255)
    assembly_name = models.CharField("Вузол", max_length=150, blank=True)
    order_condition = models.BooleanField("Умова замовлення (Усл заказа)", default=False)
    unit_qty = models.FloatField("Кількість у вузлі (Кол)", default=1.0)
    unit_measure = models.CharField("Од. вим.", max_length=20, default="шт.")
    catalog = models.ForeignKey(PartsCatalog, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Каталог")
    note = models.CharField("Примітка", max_length=200, blank=True)
    stock_qty = models.FloatField("Залишок на складі", default=0.0)
    updated_at = models.DateTimeField("Дата оновлення", auto_now=True)

    class Meta:
        verbose_name = "Запчастина (Комплектація)"
        verbose_name_plural = "5. Комплектація (Запчастини)"
        ordering = ["article"]

    def __str__(self):
        return f"[{self.article}] {self.name}"
