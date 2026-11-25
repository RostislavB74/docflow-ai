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

    def _gemini_url(self) -> str:
        domain = "aiplatform." + "googleapis.com"
        return f"https://{domain}/v1/publishers/google/models/{settings.CLOUD_AI_MODEL}:generateContent?key={settings.CLOUD_AI_API_KEY}"


    def generate_text(self, prompt: str) -> str:
        if self.use_cloud and settings.CLOUD_AI_PROVIDER == "gemini":
            resp = requests.post(
                self._gemini_url(),
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=120,
            )
            resp.raise_for_status()
            return resp.json()["candidates"]["content"]["parts"]["text"].strip()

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
            payload = {
                "contents": [
                    {
                        "parts": [
                            {"text": prompt},
                            {"inline_data": {"mime_type": "image/png", "data": b64_img}},
                        ]
                    }
                ]
            }
            resp = requests.post(self._gemini_url(), json=payload, timeout=120)
            resp.raise_for_status()
            return resp.json()["candidates"]["content"]["parts"]["text"].strip()

        resp = requests.post(
            f"{settings.OLLAMA_BASE_URL}/api/generate",
            json={"model": settings.OLLAMA_VISION_MODEL, "prompt": prompt, "images": [b64_img], "stream": False},
            timeout=240,
        )
        resp.raise_for_status()
        return resp.json().get("response", "").strip()
