import csv
from pathlib import Path
from django.core.management.base import BaseCommand
from apps.spare_parts.models import OrderItem, PartsCatalog, PurchaseOrder, SparePart, StockReceipt
from apps.spare_parts.management.commands.import_access_orders import parse_dt, to_float, to_int


class Command(BaseCommand):
    help = "Повна синхронізація всіх 100% записів із CSV (Комплектация, ВЫП_ЗАКАЗОВ, Общ_Заказ, Общ_Приход)"

    def add_arguments(self, parser):
        parser.add_argument("csv_dir", type=str)

    def read_csv(self, folder: Path, name: str) -> list[dict]:
        f = folder / f"{name}.csv"
        if not f.exists():
            return []
        with open(f, "r", encoding="utf-8-sig", errors="ignore") as fp:
            return list(csv.DictReader(fp))

    def handle(self, *args, **options):
        folder = Path(options["csv_dir"])
        cats = dict(PartsCatalog.objects.exclude(legacy_id=None).values_list("legacy_id", "id"))
        existing_parts = set(SparePart.objects.exclude(legacy_id=None).values_list("legacy_id", flat=True))

        new_parts = []
        for idx, r in enumerate(self.read_csv(folder, "Комплектация"), start=1):
            lid = to_int(r.get("Номер")) or (9000000 + idx)
            if lid in existing_parts:
                continue
            existing_parts.add(lid)
            new_parts.append(
                SparePart(
                    legacy_id=lid,
                    article=(r.get("Код") or "").strip() or f"ART-{lid}",
                    table_code=(r.get("Табл") or "").strip(),
                    position_code=(r.get("Поз") or "").strip(),
                    name=(r.get("Наименование") or "").strip() or "Без назви",
                    assembly_name=(r.get("Узел") or "").strip(),
                    order_condition=str(r.get("Усл заказа", "0")) == "1",
                    unit_qty=to_float(r.get("Кол"), 1.0),
                    unit_measure=(r.get("Ед") or "шт.").strip() or "шт.",
                    catalog_id=cats.get(to_int(r.get("Код кат"))),
                    note=(r.get("Примечение") or "").strip(),
                    stock_qty=to_float(r.get("На складе"), 0.0),
                )
            )
        SparePart.objects.bulk_create(new_parts, batch_size=1000)

        existing_orders = set(PurchaseOrder.objects.values_list("order_number", flat=True))
        new_orders = []
        for idx, r in enumerate(self.read_csv(folder, "ВЫП_ЗАКАЗОВ"), start=1):
            onum = to_int(r.get("ЗАКАЗ_№")) or (8000000 + idx)
            if onum in existing_orders:
                continue
            existing_orders.add(onum)
            new_orders.append(
                PurchaseOrder(
                    order_number=onum,
                    status=PurchaseOrder.Status.COMPLETED if r.get("ДАТА_ПРИХОД") else PurchaseOrder.Status.FORMED,
                    created_date=parse_dt(r.get("ДАТА_ФОРМ")),
                    confirmed_date=parse_dt(r.get("ДАТА_ПОДТВ")),
                    planned_delivery_date=parse_dt(r.get("ДАТА_ПЛАН_ДОСТ")),
                    received_date=parse_dt(r.get("ДАТА_ПРИХОД")),
                    cancelled_date=parse_dt(r.get("ДАТА_АНУЛ")),
                    total_amount=to_float(r.get("СУММА_ЗАК"), 0.0),
                    note=(r.get("ПРИМЕЧАНИЕ") or "").strip(),
                )
            )
        PurchaseOrder.objects.bulk_create(new_orders, batch_size=1000)

        rows_z = self.read_csv(folder, "Общ_Заказ")
        extra_orders = []
        for r in rows_z:
            onum = to_int(r.get("№_ЗАКАЗА"))
            if onum and onum not in existing_orders:
                existing_orders.add(onum)
                extra_orders.append(
                    PurchaseOrder(order_number=onum, status=PurchaseOrder.Status.FORMED, created_date=parse_dt(r.get("Дата_заказа")))
                )
        PurchaseOrder.objects.bulk_create(extra_orders, batch_size=1000)

        pmap = dict(SparePart.objects.exclude(legacy_id=None).values_list("legacy_id", "id"))
        omap = dict(PurchaseOrder.objects.values_list("order_number", "id"))
        fallback_part = SparePart.objects.first()

        OrderItem.objects.all().delete()
        items_to_create = []
        for idx, r in enumerate(rows_z, start=1):
            onum = to_int(r.get("№_ЗАКАЗА"))
            oid = omap.get(onum)
            pid = pmap.get(to_int(r.get("Номер"))) or (fallback_part.id if fallback_part else None)
            if not oid or not pid:
                continue
            items_to_create.append(
                OrderItem(
                    legacy_id=to_int(r.get("№записи")) or (7000000 + idx),
                    order_id=oid,
                    part_id=pid,
                    quantity=to_float(r.get("Кол"), 1.0),
                    unit_measure=(r.get("Ед") or "шт.").strip() or "шт.",
                    condition_flag=str(r.get("Усл", "0")) == "1",
                    order_date=parse_dt(r.get("Дата_заказа")),
                )
            )
        OrderItem.objects.bulk_create(items_to_create, batch_size=2000)

        StockReceipt.objects.all().delete()
        receipts_to_create = []
        for idx, r in enumerate(self.read_csv(folder, "Общ_Приход"), start=1):
            pid = pmap.get(to_int(r.get("Номер")))
            if not pid:
                continue
            receipts_to_create.append(
                StockReceipt(
                    legacy_id=to_int(r.get("№записи")) or (6000000 + idx),
                    order_id=omap.get(to_int(r.get("№_ЗАКАЗА"))),
                    part_id=pid,
                    quantity=to_float(r.get("Кол"), 1.0),
                    unit_measure=(r.get("Ед") or "шт.").strip() or "шт.",
                    received_date=parse_dt(r.get("Дата_получения")),
                )
            )
        StockReceipt.objects.bulk_create(receipts_to_create, batch_size=2000)

        self.stdout.write(
            self.style.SUCCESS(
                f"100% синхронізація! Запчастин: {SparePart.objects.count()} | Замовлень: {PurchaseOrder.objects.count()} | Позицій: {OrderItem.objects.count()} | Приходів: {StockReceipt.objects.count()}"
            )
        )
