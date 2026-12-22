import csv
from pathlib import Path
from django.core.management.base import BaseCommand
from apps.spare_parts.models import PurchaseOrder, SparePart, StockReceipt
from apps.spare_parts.management.commands.import_access_orders import parse_dt, to_float, to_int


class Command(BaseCommand):
    help = "Імпорт приходів зі старої бази (Общ_Приход.csv)"

    def add_arguments(self, parser):
        parser.add_argument("csv_dir", type=str)

    def handle(self, *args, **options):
        f = Path(options["csv_dir"]) / "Общ_Приход.csv"
        if not f.exists():
            self.stderr.write("Файл Общ_Приход.csv не знайдено")
            return

        pmap = dict(SparePart.objects.exclude(legacy_id=None).values_list("legacy_id", "id"))
        omap = dict(PurchaseOrder.objects.values_list("order_number", "id"))

        with open(f, "r", encoding="utf-8-sig", errors="ignore") as fp:
            reader = csv.DictReader(fp)
            self.stdout.write(f"Заголовки Общ_Приход.csv: {reader.fieldnames}")
            for r in reader:
                lid = to_int(r.get("№записи") or r.get("№ записи"))
                part_id = pmap.get(to_int(r.get("Номер")))
                if lid is None or not part_id:
                    continue
                onum = to_int(r.get("№_ЗАКАЗА") or r.get("№ ЗАКАЗА"))
                dt_raw = r.get("Дата_получения") or r.get("Дата получения") or ""
                StockReceipt.objects.update_or_create(
                    legacy_id=lid,
                    defaults={
                        "order_id": omap.get(onum),
                        "part_id": part_id,
                        "quantity": to_float(r.get("Кол"), 1.0),
                        "unit_measure": (r.get("Ед") or "шт.").strip() or "шт.",
                        "received_date": parse_dt(dt_raw),
                    },
                )

        self.stdout.write(self.style.SUCCESS(f"Приходів у базі: {StockReceipt.objects.count()}"))
