from rest_framework import serializers
from apps.spare_parts.models import OrderItem, PurchaseOrder, SparePart


class SparePartSerializer(serializers.ModelSerializer):
    catalog_name = serializers.CharField(source="catalog.name", read_only=True, default="")
    document_id = serializers.IntegerField(source="catalog.document_id", read_only=True, default=None)

    class Meta:
        model = SparePart
        fields = [
            "id", "legacy_id", "article", "name", "assembly_name",
            "table_code", "position_code", "unit_qty", "unit_measure",
            "stock_qty", "note", "catalog_name", "document_id",
        ]


class OrderItemSerializer(serializers.ModelSerializer):
    article = serializers.CharField(source="part.article", read_only=True)
    part_name = serializers.CharField(source="part.name", read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "part", "article", "part_name", "quantity", "unit_measure", "order_date"]


class PurchaseOrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = ["id", "order_number", "status", "status_display", "created_date", "planned_delivery_date", "total_amount", "note", "items"]
