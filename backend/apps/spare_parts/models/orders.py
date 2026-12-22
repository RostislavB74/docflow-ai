from django.conf import settings
from django.db import models
from .catalog import SparePart


class PurchaseOrder(models.Model):
    class Status(models.TextChoices):
        CURRENT = "current", "Поточне замовлення (Чернетка)"
        FORMED = "formed", "Сформовано"
        CONFIRMED = "confirmed", "Підтверджено постачальником"
        PARTIAL = "partial", "Частково отримано"
        COMPLETED = "completed", "Виконано (Прихід на склад)"
        CANCELLED = "cancelled", "Анульовано"

    order_number = models.IntegerField("№ Замовлення", unique=True, db_index=True)
    status = models.CharField("Статус", max_length=20, choices=Status.choices, default=Status.CURRENT)
    created_date = models.DateField("Дата формування", null=True, blank=True)
    confirmed_date = models.DateField("Дата підтвердження", null=True, blank=True)
    planned_delivery_date = models.DateField("Планова дата доставки", null=True, blank=True)
    received_date = models.DateField("Дата приходу", null=True, blank=True)
    cancelled_date = models.DateField("Дата анулювання", null=True, blank=True)
    total_amount = models.DecimalField("Сума замовлення", max_digits=12, decimal_places=2, default=0)
    note = models.TextField("Примітка", blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        verbose_name = "Замовлення ЗІП"
        verbose_name_plural = "6. Замовлення (Поточні та Виконання)"
        ordering = ["-order_number"]

    def __str__(self):
        return f"Замовлення №{self.order_number} ({self.get_status_display()})"


class OrderItem(models.Model):
    legacy_id = models.IntegerField("№ запису (Общ_Заказ)", unique=True, null=True, blank=True)
    order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="items", verbose_name="Замовлення")
    part = models.ForeignKey(SparePart, on_delete=models.CASCADE, related_name="order_items", verbose_name="Запчастина")
    quantity = models.FloatField("Кількість", default=1.0)
    unit_measure = models.CharField("Од. вим.", max_length=30, default="шт.")
    condition_flag = models.BooleanField("Умова", default=False)
    order_date = models.DateField("Дата замовлення", null=True, blank=True)

    class Meta:
        verbose_name = "Позиція замовлення"
        verbose_name_plural = "7. Позиції замовлень (Общ_Заказ)"

    def __str__(self):
        return f"Зам. №{self.order.order_number}: {self.part.article} x {self.quantity}"


class StockReceipt(models.Model):
    legacy_id = models.IntegerField("№ запису (Общ_Приход)", unique=True, null=True, blank=True)
    order = models.ForeignKey(
        PurchaseOrder, on_delete=models.SET_NULL, null=True, blank=True, related_name="receipts", verbose_name="Замовлення"
    )
    part = models.ForeignKey(SparePart, on_delete=models.CASCADE, related_name="receipts", verbose_name="Запчастина")
    quantity = models.FloatField("Отримано кількість", default=1.0)
    unit_measure = models.CharField("Од. вим.", max_length=30, default="шт.")
    received_date = models.DateField("Дата отримання", null=True, blank=True)

    class Meta:
        verbose_name = "Прихід на склад"
        verbose_name_plural = "8. Прихід ЗІП (Общ_Приход)"
        ordering = ["-received_date"]

    def __str__(self):
        return f"Прихід: {self.part.article} ({self.quantity} {self.unit_measure})"
