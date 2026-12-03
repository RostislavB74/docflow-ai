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
