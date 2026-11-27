import base64
import requests
from django.conf import settings


class UniversalAIRouter:
    def __init__(self, security_level: str):
        self.mode = settings.AI_EXECUTION_MODE
        self.security_level = security_level
        self.target = self._resolve_target()

    def _resolve_target(self) -> str:
        if self.mode == "offline_no_ai":
            return "offline"

        if self.mode == "cloud_only":
            if self.security_level == "confidential":
                raise PermissionError(
                    "Режим 'cloud_only': відправка документів із грифом ДСК у зовнішні хмарні моделі заборонена!"
                )
            if not settings.CLOUD_AI_API_KEY:
                return "offline"
            return "cloud"

        # Режим 'hybrid' (за замовчуванням)
        if self.security_level == "public" and settings.CLOUD_AI_API_KEY:
            return "cloud"
        return "ollama"

    @property
    def provider_label(self) -> str:
        if self.target == "cloud":
            return f"Cloud ({settings.CLOUD_AI_MODEL})"
        if self.target == "ollama":
            return f"Local Ollama ({settings.OLLAMA_MODEL})"
        return "Offline Parser (No LLM)"

    def _call_openai_compatible(self, messages: list) -> str:
        headers = {
            "Authorization": f"Bearer {settings.CLOUD_AI_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com",
            "X-Title": "DocFlow AI Pipeline",
        }
        payload = {"model": settings.CLOUD_AI_MODEL, "messages": messages}
        resp = requests.post(
            f"{settings.CLOUD_AI_BASE_URL}/chat/completions",
            headers=headers,
            json=payload,
            timeout=120,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()

    def generate_text(self, prompt: str) -> str:
        if self.target == "offline":
            return ""
        if self.target == "cloud":
            return self._call_openai_compatible([{"role": "user", "content": prompt}])

        resp = requests.post(
            f"{settings.OLLAMA_BASE_URL}/api/generate",
            json={"model": settings.OLLAMA_MODEL, "prompt": prompt, "stream": False},
            timeout=180,
        )
        resp.raise_for_status()
        return resp.json().get("response", "").strip()

    def analyze_image(self, image_bytes: bytes, prompt: str) -> str:
        if self.target == "offline":
            return "Без схем"
        b64_img = base64.b64encode(image_bytes).decode("utf-8")

        if self.target == "cloud":
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{b64_img}"},
                        },
                    ],
                }
            ]
            return self._call_openai_compatible(messages)

        resp = requests.post(
            f"{settings.OLLAMA_BASE_URL}/api/generate",
            json={
                "model": settings.OLLAMA_MODEL,
                "prompt": prompt,
                "images": [b64_img],
                "stream": False,
            },
            timeout=240,
        )
        resp.raise_for_status()
        return resp.json().get("response", "").strip()
