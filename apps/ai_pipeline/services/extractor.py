import time
from pathlib import Path
import fitz
from .llm_router import HybridAIRouter


def process_document_file(file_path: Path, security_level: str) -> dict:
    router = HybridAIRouter(security_level=security_level)
    parts = []

    if file_path.suffix.lower() == ".pdf":
        doc = fitz.open(str(file_path))
        for page_num, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            if len(text) >= 80:
                parts.append(f"--- Сторінка {page_num} ---\n{text}")
                if page.get_images(full=True) and page_num <= 8:
                    pix = page.get_pixmap(dpi=130)
                    desc = router.analyze_image(
                        pix.tobytes("png"),
                        "Опиши схему, креслення або таблицю на сторінці українською. Якщо лише текст — напиши 'Без схем'."
                    )
                    if "Без схем" not in desc:
                        parts.append(f"[Схема зі стор. {page_num}]:\n{desc}")
                    if router.use_cloud:
                        time.sleep(2)
            else:
                pix = page.get_pixmap(dpi=150)
                ocr = router.analyze_image(
                    pix.tobytes("png"),
                    "Розпізнай увесь текст та опиши схеми/таблиці зі сторінки українською мовою:"
                )
                parts.append(f"--- Сторінка {page_num} (Vision OCR) ---\n{ocr}")
                if router.use_cloud:
                    time.sleep(2)
        doc.close()
    else:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            parts.append(f.read())

    full_text = "\n\n".join(parts).strip()
    sample = full_text[:6000]
    summary = router.generate_text(f"Зроби коротку ділову анотацію (3 речення) українською:\n\n{sample}")
    if router.use_cloud:
        time.sleep(2)
    tags = router.generate_text(f"Виділи 6 ключових тегів через кому без зайвого тексту:\n\n{sample}")

    return {
        "extracted_text": full_text,
        "summary": summary,
        "tags": [t.strip().strip(".") for t in tags.split(",") if t.strip()][:8],
        "provider": router.provider_label,
    }
