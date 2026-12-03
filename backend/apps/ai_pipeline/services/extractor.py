import time
from pathlib import Path
import fitz
from django.conf import settings
from .llm_router import UniversalAIRouter


def _page_has_scheme_or_image(page: fitz.Page) -> bool:
    for img in page.get_images(full=True):
        _, _, width, height, *_ = img
        if width >= 150 and height >= 150:
            return True
        # Векторні креслення та схеми (у System Ceramics / SACMI креслення складаються з десятків векторних контурів)
    if len(page.get_drawings()) >= 35:
        return True
    return False

def process_document_file(file_path: Path, security_level: str) -> dict:
    router = UniversalAIRouter(security_level=security_level)
    can_vision = (router.target == "ollama") or (
        router.target == "cloud" and getattr(settings, "CLOUD_AI_VISION_ENABLED", False)
    )
    parts = []
    pages_data = []

    if file_path.suffix.lower() == ".pdf":
        doc = fitz.open(str(file_path))
        for page_num, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            has_scheme = _page_has_scheme_or_image(page)
            page_png = None
            vision_desc = ""

            if len(text) >= 80:
                parts.append(f"--- Сторінка {page_num} ---\n{text}")
                if has_scheme:
                    pix = page.get_pixmap(dpi=150)
                    page_png = pix.tobytes("png")
                    if page_num <= 15 and can_vision:
                        desc = router.analyze_image(
                            page_png,
                            "Ти технічний перекладач. Опиши схему, креслення або вузол на сторінці ВИКЛЮЧНО УКРАЇНСЬКОЮ МОВОЮ. Якщо на сторінці немає схеми — напиши 'Без схем'.",
                        )
                        if "Без схем" not in desc:
                            vision_desc = desc
                            parts.append(f"[Схема зі стор. {page_num}]:\n{desc}")
                        if router.target == "cloud":
                            time.sleep(2)
            else:
                pix = page.get_pixmap(dpi=150)
                page_png = pix.tobytes("png")
                has_scheme = True
                if not can_vision:
                    text = (
                        "(Скан або графічна схема — збережено зображення для перегляду)"
                    )
                    parts.append(f"--- Сторінка {page_num} ---\n{text}")
                else:
                    ocr = router.analyze_image(
                        page_png,
                        "Розпізнай текст та опиши технічну схему зі сторінки ВИКЛЮЧНО УКРАЇНСЬКОЮ МОВОЮ:",
                    )
                    text = ocr
                    vision_desc = ocr
                    parts.append(f"--- Сторінка {page_num} (Vision OCR) ---\n{ocr}")
                    if router.target == "cloud":
                        time.sleep(2)

            if has_scheme and page_png:
                pages_data.append(
                    {
                        "page_number": page_num,
                        "has_scheme": True,
                        "image_bytes": page_png,
                        "extracted_text": text,
                        "vision_description": vision_desc,
                    }
                )
        doc.close()
    else:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            parts.append(f.read())

    full_text = "\n\n".join(parts).strip()
    sample = full_text[:6000]

    if router.target == "offline" or not sample:
        summary = (
            (sample[:400].replace("\n", " ") + "...") if sample else "Текст відсутній."
        )
        raw_tags = []
    else:
        summary = router.generate_text(
            "IMPORTANT: Answer STRICTLY in Ukrainian language (українською мовою), even if the source text is in English or Italian.\n"
            f"Напиши коротку ділову анотацію (3-4 речення) технічного документа українською мовою (вкажи модель обладнання, виробника та призначення):\n\n{sample}"
        )
        if router.target == "cloud":
            time.sleep(1)
        tags_str = router.generate_text(
            "IMPORTANT: Answer STRICTLY in Ukrainian language (українською мовою) plus exact machine model codes.\n"
            f"Виділи 6-8 ключових тегів українською мовою через кому без зайвого тексту та без пояснень:\n\n{sample}"
        )
        raw_tags = [t.strip().strip(".") for t in tags_str.split(",") if t.strip()][:8]

    return {
        "extracted_text": full_text,
        "summary": summary,
        "tags": raw_tags,
        "provider": router.provider_label,
        "pages": pages_data,
    }
