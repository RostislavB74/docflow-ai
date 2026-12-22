from django.contrib import admin
from django.http import HttpResponse
from unfold.admin import ModelAdmin, TabularInline
from apps.spare_parts.models import (
    Department,
    Equipment,
    Manufacturer,
    OrderItem,
    PartsCatalog,
    PurchaseOrder,
    SparePart,
    StockReceipt,
)
from apps.spare_parts.services import build_order_excel, build_order_word


@admin.register(Department)
class DepartmentAdmin(ModelAdmin):
    list_display = ("legacy_id", "name")
    search_fields = ("name",)


@admin.register(Manufacturer)
class ManufacturerAdmin(ModelAdmin):
    list_display = ("legacy_id", "name", "department")
    list_filter = ("department",)
    search_fields = ("name",)


@admin.register(Equipment)
class EquipmentAdmin(ModelAdmin):
    list_display = ("legacy_id", "equipment_type", "name", "manufacturer")
    list_filter = ("manufacturer",)
    search_fields = ("name", "equipment_type")


@admin.register(PartsCatalog)
class PartsCatalogAdmin(ModelAdmin):
    list_display = ("legacy_id", "name", "equipment", "document")
    list_filter = ("equipment",)
    search_fields = ("name",)


@admin.register(SparePart)
class SparePartAdmin(ModelAdmin):
    list_display = ("article", "name", "assembly_name", "table_code", "position_code", "catalog", "stock_qty", "unit_measure")
    search_fields = ("article", "name", "assembly_name", "table_code")
    list_filter = ("catalog", "order_condition")


class OrderItemInline(TabularInline):
    model = OrderItem
    extra = 1
    autocomplete_fields = ["part"]


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(ModelAdmin):
    list_display = ("order_number", "status", "created_date", "planned_delivery_date", "total_amount")
    list_filter = ("status", "created_date")
    search_fields = ("order_number", "note")
    inlines = [OrderItemInline]
    actions = ["export_selected_excel", "export_selected_word"]

    @admin.action(description="Експортувати вибране замовлення в Excel (.xlsx)")
    def export_selected_excel(self, request, queryset):
        order = queryset.first()
        if not order:
            return
        buf = build_order_excel(order)
        resp = HttpResponse(buf.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        resp["Content-Disposition"] = f'attachment; filename="Order_{order.order_number}.xlsx"'
        return resp

    @admin.action(description="Експортувати вибране замовлення в Word (.docx)")
    def export_selected_word(self, request, queryset):
        order = queryset.first()
        if not order:
            return
        buf = build_order_word(order)
        resp = HttpResponse(
            buf.getvalue(), content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
        resp["Content-Disposition"] = f'attachment; filename="Order_{order.order_number}.docx"'
        return resp


@admin.register(StockReceipt)
class StockReceiptAdmin(ModelAdmin):
    list_display = ("received_date", "order", "part", "quantity", "unit_measure")
    list_filter = ("received_date",)
    search_fields = ("part__article", "part__name")
