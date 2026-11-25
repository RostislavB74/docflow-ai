from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def write_file(rel_path: str, content: str) -> None:
    target = PROJECT_ROOT / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))


def main() -> None:
    print("[1/3] Creating Hybrid AI Router (Local Ollama vs Cloud API)...")
    write_file(
        "apps/ai_pipeline/services/llm_router.py",
        """
import base64
import requests
from django.conf import settings


class HybridAIRouter:
    def __init__(self, security_level: str):
        self.use_cloud = (
            security_level == "public"
            and settings.CLOUD_AI_ENABLED
            and bool(settings.CLOUD_AI_API_KEY)
        )

    @property
    def provider_label(self) -> str:
        if self.use_cloud:
            return f"Cloud ({settings.CLOUD_AI_PROVIDER}:{settings.CLOUD_AI_MODEL})"
        return f"Local Ollama ({settings.OLLAMA_TEXT_MODEL})"

    def generate_text(self, prompt: str) -> str:
        if self.use_cloud and settings.CLOUD_AI_PROVIDER == "gemini":
            url = f"https://googleapis.com{settings.CLOUD_AI_MODEL}:generateContent?key={settings.CLOUD_AI_API_KEY}"
            resp = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=120)
            resp.raise_for_status()
            return resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()

        resp = requests.post(
            f"{settings.OLLAMA_BASE_URL}/api/generate",
            json={"model": settings.OLLAMA_TEXT_MODEL, "prompt": prompt, "stream": False},
            timeout=180,
        )
        resp.raise_for_status()
        return resp.json().get("response", "").strip()

    def analyze_image(self, image_bytes: bytes, prompt: str) -> str:
        b64_img = base64.b64encode(image_bytes).decode("utf-8")
        if self.use_cloud and settings.CLOUD_AI_PROVIDER == "gemini":
            url = f"https://googleapis.com{settings.CLOUD_AI_MODEL}:generateContent?key={settings.CLOUD_AI_API_KEY}"
            payload = {"contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": "image/png", "data": b64_img}}]}]}
            resp = requests.post(url, json=payload, timeout=120)
            resp.raise_for_status()
            return resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()

        resp = requests.post(
            f"{settings.OLLAMA_BASE_URL}/api/generate",
            json={"model": settings.OLLAMA_VISION_MODEL, "prompt": prompt, "images": [b64_img], "stream": False},
            timeout=240,
        )
        resp.raise_for_status()
        return resp.json().get("response", "").strip()
""",
    )

    print("[2/3] Creating PDF/Vision Extractor & Open WebUI Publisher...")
    write_file(
        "apps/ai_pipeline/services/extractor.py",
        """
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
                parts.append(f"--- Сторінка {page_num} ---\\n{text}")
                if page.get_images(full=True) and page_num <= 12:
                    pix = page.get_pixmap(dpi=130)
                    desc = router.analyze_image(
                        pix.tobytes("png"),
                        "Опиши схему, креслення або таблицю на сторінці українською. Якщо лише текст — напиши 'Без схем'."
                    )
                    if "Без схем" not in desc:
                        parts.append(f"[Схема зі стор. {page_num}]:\\n{desc}")
            else:
                pix = page.get_pixmap(dpi=150)
                ocr = router.analyze_image(
                    pix.tobytes("png"),
                    "Розпізнай увесь текст та опиши схеми/таблиці зі сторінки українською мовою:"
                )
                parts.append(f"--- Сторінка {page_num} (Vision OCR) ---\\n{ocr}")
        doc.close()
    else:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            parts.append(f.read())

    full_text = "\\n\\n".join(parts).strip()
    sample = full_text[:6000]
    summary = router.generate_text(f"Зроби коротку ділову анотацію (3 речення) українською:\\n\\n{sample}")
    tags = router.generate_text(f"Виділи 6 ключових тегів через кому без зайвого тексту:\\n\\n{sample}")

    return {
        "extracted_text": full_text,
        "summary": summary,
        "tags": [t.strip().strip(".") for t in tags.split(",") if t.strip()][:8],
        "provider": router.provider_label,
    }
""",
    )

    write_file(
        "apps/ai_pipeline/services/openwebui_client.py",
        """
from pathlib import Path
import requests
from django.conf import settings


def upload_to_openwebui(file_path: Path, collection_id: str = "") -> str:
    if not settings.OPENWEBUI_API_KEY:
        return ""
    headers = {"Authorization": f"Bearer {settings.OPENWEBUI_API_KEY}"}
    with open(file_path, "rb") as f:
        resp = requests.post(
            f"{settings.OPENWEBUI_BASE_URL}/api/v1/files/",
            headers=headers,
            files={"file": (file_path.name, f, "text/plain")},
            timeout=60,
        )
    resp.raise_for_status()
    file_id = resp.json().get("id", "")

    if file_id and collection_id:
        add_resp = requests.post(
            f"{settings.OPENWEBUI_BASE_URL}/api/v1/knowledge/{collection_id}/file/add",
            headers={**headers, "Content-Type": "application/json"},
            json={"file_id": file_id},
            timeout=60,
        )
        add_resp.raise_for_status()
    return file_id
""",
    )

    write_file(
        "apps/ai_pipeline/services/__init__.py",
        """
from .extractor import process_document_file
from .llm_router import HybridAIRouter
from .openwebui_client import upload_to_openwebui

__all__ = ["HybridAIRouter", "process_document_file", "upload_to_openwebui"]
""",
    )
    print("Done! AI services created successfully.")


if __name__ == "__main__":
    main()
