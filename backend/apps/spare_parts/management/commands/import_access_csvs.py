import csv
from datetime import datetime
from pathlib import Path
from django.core.management.base import BaseCommand
from apps.spare_parts.models import (
    Department, Equipment, Manufacturer, OrderItem, PartsCatalog, PurchaseOrder, SparePart, StockReceipt,
)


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
    help = "Імпорт вивантажених CSV-таблиць із dbЗИП.mdb у PostgreSQL"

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
        for r in self.read_csv(folder, "РАЗДЕЛ"):
            lid = to_int(r.get("№Раздел"))
            if lid is not None:
                Department.objects.update_or_create(legacy_id=lid, defaults={"name": r.get("РАЗДЕЛ", "").strip()})

        for r in self.read_csv(folder, "фирмы"):
            lid = to_int(r.get("Код фирмы"))
            if lid is not None:
                dep = Department.objects.filter(legacy_id=to_int(r.get("№Раздел"))).first()
                Manufacturer.objects.update_or_create(legacy_id=lid, defaults={"name": r.get("фирма", "").strip(), "department": dep})

        for r in self.read_csv(folder, "оборудование"):
            lid = to_int(r.get("Код оборудования"))
            if lid is not None:
                mfr = Manufacturer.objects.filter(legacy_id=to_int(r.get("Код фирмы"))).first()
                Equipment.objects.update_or_create(
                    legacy_id=lid,
                    defaults={"equipment_type": r.get("Тип", "").strip(), "name": r.get("Наименование", "").strip(), "manufacturer": mfr},
                )

        for r in self.read_csv(folder, "Каталог"):
            lid = to_int(r.get("Код кат"))
            if lid is not None:
                eq = Equipment.objects.filter(legacy_id=to_int(r.get("Код оборудования"))).first()
                PartsCatalog.objects.update_or_create(legacy_id=lid, defaults={"name": r.get("Каталог", "").strip(), "equipment": eq})
        for r in self.read_csv(folder, "Комплектация"):
            lid = to_int(r.get("Номер"))
            if lid is not None:
                cat = PartsCatalog.objects.filter(legacy_id=to_int(r.get("Код кат"))).first()
                SparePart.objects.update_or_create(
                    legacy_id=lid,
                    defaults={
                        "article": r.get("Код", "").strip() or f"NO-CODE-{lid}",
                        "table_code": r.get("Табл", "").strip(),
                        "position_code": r.get("Поз", "").strip(),
                        "name": r.get("Наименование", "").strip() or "Без назви",
                        "assembly_name": r.get("Узел", "").strip(),
                        "order_condition": str(r.get("Усл заказа", "0")) == "1",
                        "unit_qty": to_float(r.get("Кол"), 1.0),
                        "unit_measure": r.get("Ед", "шт.").strip() or "шт.",
                        "catalog": cat,
                        "note": r.get("Примечение", "").strip(),
                        "stock_qty": to_float(r.get("На складе"), 0.0),
                    },
                )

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
                    defaults={
                        "status": PurchaseOrder.Status.CURRENT,
                        "created_date": parse_dt(r.get("ДАТА")),
                        "note": r.get("ПРИМЕЧАНИЕ", "").strip(),
                    },
                )

        for r in self.read_csv(folder, "Общ_Заказ"):
            lid = to_int(r.get("№записи"))
            onum = to_int(r.get("№_ЗАКАЗА"))
            part = SparePart.objects.filter(legacy_id=to_int(r.get("Номер"))).first()
            if lid is not None and onum is not None and part:
                order, _ = PurchaseOrder.objects.get_or_create(order_number=onum)
                OrderItem.objects.update_or_create(
                    legacy_id=lid,
                    defaults={
                        "order": order,
                        "part": part,
                        "quantity": to_float(r.get("Кол"), 1.0),
                        "unit_measure": r.get("Ед", "шт.").strip() or "шт.",
                        "condition_flag": str(r.get("Усл", "0")) == "1",
                        "order_date": parse_dt(r.get("Дата_заказа")),
                    },
                )

        for r in self.read_csv(folder, "Общ_Приход"):
            lid = to_int(r.get("№записи"))
            part = SparePart.objects.filter(legacy_id=to_int(r.get("Номер"))).first()
            if lid is not None and part:
                order = PurchaseOrder.objects.filter(order_number=to_int(r.get("№_ЗАКАЗА"))).first()
                StockReceipt.objects.update_or_create(
                    legacy_id=lid,
                    defaults={
                        "order": order,
                        "part": part,
                        "quantity": to_float(r.get("Кол"), 1.0),
                        "unit_measure": r.get("Ед", "шт.").strip() or "шт.",
                        "received_date": parse_dt(r.get("Дата_получения")),
                    },
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Міграція завершена! Запчастин у базі: {SparePart.objects.count()}, Замовлень: {PurchaseOrder.objects.count()}"
            )
        )
