import io
from docx import Document as DocxDocument
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from apps.spare_parts.models import PurchaseOrder


def build_order_excel(order: PurchaseOrder) -> io.BytesIO:
    wb = Workbook()
    ws = wb.active
    ws.title = f"Order_{order.order_number}"

    ws.append([f"ЗАМОВЛЕННЯ НА ЗАПЧАСТИНИ № {order.order_number}"])
    ws["A1"].font = Font(bold=True, size=14)
    ws.append([f"Дата формування: {order.created_date or '—'} | Статус: {order.get_status_display()}"])
    if order.note:
        ws.append([f"Примітка: {order.note}"])
    ws.append([])

    headers = ["№", "Каталожний код (Артикул)", "Найменування", "Вузол", "Табл / Поз", "Каталог", "К-сть", "Од. вим."]
    ws.append(headers)
    for cell in ws[ws.max_row]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    for idx, item in enumerate(order.items.select_related("part", "part__catalog").all(), start=1):
        p = item.part
        tab_pos = f"{p.table_code} / {p.position_code}".strip(" /")
        cat_name = p.catalog.name if p.catalog else "—"
        ws.append([idx, p.article, p.name, p.assembly_name, tab_pos, cat_name, item.quantity, item.unit_measure])

    for col in ws.columns:
        max_len = max(len(str(c.value or "")) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 45)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def build_order_word(order: PurchaseOrder) -> io.BytesIO:
    doc = DocxDocument()
    doc.add_heading(f"ЗАМОВЛЕННЯ НА ЗАПЧАСТИНИ № {order.order_number}", level=1)
    doc.add_paragraph(f"Дата формування: {order.created_date or '—'} | Статус: {order.get_status_display()}")
    if order.note:
        doc.add_paragraph(f"Примітка: {order.note}")

    items = list(order.items.select_related("part", "part__catalog").all())
    table = doc.add_table(rows=1, cols=7)
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    titles = ["№", "Артикул", "Найменування", "Вузол", "Табл / Поз", "К-сть", "Од."]
    for i, t in enumerate(titles):
        hdr[i].text = t

    for idx, item in enumerate(items, start=1):
        p = item.part
        row = table.add_row().cells
        row[0].text = str(idx)
        row[1].text = p.article
        row[2].text = p.name
        row[3].text = p.assembly_name or "—"
        row[4].text = f"{p.table_code} / {p.position_code}".strip(" /") or "—"
        row[5].text = str(item.quantity)
        row[6].text = item.unit_measure

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf
