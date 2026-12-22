import csv
from datetime import datetime
from pathlib import Path
from django.core.management.base import BaseCommand
from apps.spare_parts.models import OrderItem, PurchaseOrder, SparePart, StockReceipt


def parse_dt(val: str):
    val = (val or "").strip()
    if not val:
        return None
    for fmt in ("%m/%d/%y %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%d.%m.%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(val, fmt).date()
        except ValueError:
            continue
    return None


def to_int(val, default=None):
    try:
        return int(float(val))
    except (ValueError, TypeError):
        return default


def to_float(val, default=0.0):
    try:
        return float(str(val).replace(",", "."))
    except (ValueError, TypeError):
        return default


class Command(BaseCommand):
    help = "Імпорт замовлень, позицій та приходу зі старої бази dbЗИП.mdb"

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
        for r in self.read_csv(folder, "ВЫП_ЗАКАЗОВ"):
            onum = to_int(r.get("ЗАКАЗ_№"))
            if onum is not None:
                PurchaseOrder.objects.update_or_create(
                    order_number=onum,
                    defaults={
                        "status": PurchaseOrder.Status.COMPLETED if r.get("ДАТА_ПРИХОД") else PurchaseOrder.Status.FORMED,
                        "created_date": parse_dt(r.get("ДАТА_ФОРМ")),
                        "confirmed_date": parse_dt(r.get("ДАТА_ПОДТВ")),
                        "planned_delivery_date": parse_dt(r.get("ДАТА_ПЛАН_ДОСТ")),
                        "received_date": parse_dt(r.get("ДАТА_ПРИХОД")),
                        "cancelled_date": parse_dt(r.get("ДАТА_АНУЛ")),
                        "total_amount": to_float(r.get("СУММА_ЗАК"), 0.0),
                        "note": r.get("ПРИМЕЧАНИЕ", "").strip(),
                    },
                )

        for r in self.read_csv(folder, "ТЕКУЩИЙ_ЗАКАЗ"):
            onum = to_int(r.get("№_ЗАКАЗА")) or to_int(r.get("№ТЕКУЩЕГО_ЗАКАЗА"))
            if onum is not None:
                PurchaseOrder.objects.get_or_create(
                    order_number=onum,
                    defaults={"status": PurchaseOrder.Status.CURRENT, "created_date": parse_dt(r.get("ДАТА")), "note": r.get("ПРИМЕЧАНИЕ", "").strip()},
                )

        parts_map = dict(SparePart.objects.exclude(legacy_id=None).values_list("legacy_id", "id"))
        for r in self.read_csv(folder, "Общ_Заказ"):
            lid = to_int(r.get("№записи"))
            onum = to_int(r.get("№_ЗАКАЗА"))
            part_id = parts_map.get(to_int(r.get("Номер")))
            if lid is not None and onum is not None and part_id:
                order, _ = PurchaseOrder.objects.get_or_create(order_number=onum)
                OrderItem.objects.update_or_create(
                    legacy_id=lid,
                    defaults={
                        "order": order,
                        "part_id": part_id,
                        "quantity": to_float(r.get("Кол"), 1.0),
                        "unit_measure": r.get("Ед", "шт.").strip() or "шт.",
                        "condition_flag": str(r.get("Усл", "0")) == "1",
                        "order_date": parse_dt(r.get("Дата_заказа")),
                    },
                )

        for r in self.read_csv(folder, "Общ_Приход"):
            lid = to_int(r.get("№записи"))
            part_id = parts_map.get(to_int(r.get("Номер")))
            if lid is not None and part_id:
                order = PurchaseOrder.objects.filter(order_number=to_int(r.get("№_ЗАКАЗА"))).first()
                StockReceipt.objects.update_or_create(
                    legacy_id=lid,
                    defaults={
                        "order": order,
                        "part_id": part_id,
                        "quantity": to_float(r.get("Кол"), 1.0),
                        "unit_measure": r.get("Ед", "шт.").strip() or "шт.",
                        "received_date": parse_dt(r.get("Дата_получения")),
                    },
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Імпорт завершено! Замовлень: {PurchaseOrder.objects.count()} | Позицій: {OrderItem.objects.count()} | Приходів: {StockReceipt.objects.count()}"
            )
        )
