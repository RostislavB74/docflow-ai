from django.db.models import Max, Q
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.spare_parts.models import OrderItem, PurchaseOrder, SparePart
from apps.spare_parts.serializers import PurchaseOrderSerializer, SparePartSerializer
from apps.spare_parts.services import build_order_excel, build_order_word


class SparePartViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = SparePartSerializer

    def get_queryset(self):
        qs = SparePart.objects.select_related("catalog", "catalog__document").all()
        q = self.request.query_params.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(article__icontains=q) | Q(name__icontains=q) | Q(assembly_name__icontains=q) | Q(table_code__icontains=q)
            )
        return qs[:100]


class PurchaseOrderViewSet(viewsets.ModelViewSet):
    queryset = PurchaseOrder.objects.prefetch_related("items", "items__part").all()
    serializer_class = PurchaseOrderSerializer

    @action(detail=False, methods=["post"], url_path="add-part")
    def add_part(self, request):
        part_id = request.data.get("part_id")
        qty = float(request.data.get("quantity", 1))
        part = SparePart.objects.filter(id=part_id).first()
        if not part:
            return Response({"error": "Запчастину не знайдено."}, status=status.HTTP_404_NOT_FOUND)

        order = PurchaseOrder.objects.filter(status=PurchaseOrder.Status.CURRENT).first()
        if not order:
            max_num = PurchaseOrder.objects.aggregate(m=Max("order_number"))["m"] or 0
            order = PurchaseOrder.objects.create(
                order_number=max_num + 1,
                status=PurchaseOrder.Status.CURRENT,
                created_date=timezone.localdate(),
                created_by=request.user,
            )

        item, created = OrderItem.objects.get_or_create(
            order=order, part=part, defaults={"quantity": qty, "unit_measure": part.unit_measure, "order_date": timezone.localdate()}
        )
        if not created:
            item.quantity += qty
            item.save()
        return Response(PurchaseOrderSerializer(order).data)

    @action(detail=True, methods=["get"], url_path="export-excel")
    def export_excel(self, request, pk=None):
        order = self.get_object()
        buf = build_order_excel(order)
        resp = HttpResponse(buf.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        resp["Content-Disposition"] = f'attachment; filename="Order_{order.order_number}.xlsx"'
        return resp

    @action(detail=True, methods=["get"], url_path="export-word")
    def export_word(self, request, pk=None):
        order = self.get_object()
        buf = build_order_word(order)
        resp = HttpResponse(buf.getvalue(), content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        resp["Content-Disposition"] = f'attachment; filename="Order_{order.order_number}.docx"'
        return resp
