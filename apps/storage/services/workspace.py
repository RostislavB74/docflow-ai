import os
import shutil
from pathlib import Path
from django.conf import settings


def ensure_storage_directories() -> None:
    for directory in [
        settings.BASE_STORAGE_DIR,
        settings.INBOX_DIR,
        settings.VERIFIED_STORAGE_DIR,
        settings.ARCHIVE_DIR,
        settings.TEMP_DIR,
    ]:
        os.makedirs(directory, exist_ok=True)

    for cat in settings.STORAGE_CATEGORIES:
        os.makedirs(settings.VERIFIED_STORAGE_DIR / cat, exist_ok=True)


def move_to_verified(content: str, filename: str, subfolder: str) -> Path:
    target_dir = settings.VERIFIED_STORAGE_DIR / subfolder
    target_dir.mkdir(parents=True, exist_ok=True)
    out_path = target_dir / filename
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)
    return out_path


def archive_source_file(source_path: str) -> str:
    src = Path(source_path)
    if src.exists() and settings.POST_APPROVE_ACTION == "move_to_archive":
        dst = settings.ARCHIVE_DIR / src.name
        shutil.move(str(src), str(dst))
        return str(dst)
    return source_path
