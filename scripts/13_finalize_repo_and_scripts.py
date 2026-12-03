import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = PROJECT_ROOT / "scripts"


def write_file(rel_path: str, content: str, is_windows_cmd: bool = False) -> None:
    target = PROJECT_ROOT / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    nl = "\(\r\\)n" if is_windows_cmd else "\n"
    text = content.lstrip("\n").replace("\(\r\\)n", "\n").replace("\n", nl)
    with open(target, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def main() -> None:
    print("[1/4] Archiving one-off bootstrap scripts into scripts/bootstrap/...")
    bootstrap_dir = SCRIPTS_DIR / "bootstrap"
    bootstrap_dir.mkdir(exist_ok=True)
    for py_file in sorted(SCRIPTS_DIR.glob("*.py")):
        if py_file.name[:2].isdigit() and not py_file.name.startswith("13_"):
            shutil.move(str(py_file), str(bootstrap_dir / py_file.name))

    print("[2/4] Creating daily Windows (.cmd) and Linux (.sh) operational scripts...")
    write_file(
        "scripts/run_local.cmd",
        """
@echo off
cd /d "%~dp0.."
echo Starting DocFlow AI (Backend + Frontend + Celery)...
docker compose -f docker-compose.local.yml up -d
echo Done! Portal: http://localhost:3001 | Admin: http://localhost:8001/admin/ | Swagger: http://localhost:8001/api/docs/
pause
""",
        is_windows_cmd=True,
    )
    write_file(
        "scripts/run_local.sh",
        """
#!/usr/bin/env bash
set -e
cd "\$(dirname "\$0")/.."
docker compose -f docker-compose.local.yml up -d
echo "DocFlow AI started -> Portal: http://localhost:3001 | Admin: http://localhost:8001/admin/"
""",
    )
    write_file(
        "scripts/make_migrate.cmd",
        """
@echo off
cd /d "%~dp0.."
docker compose -f docker-compose.local.yml exec web python manage.py makemigrations
docker compose -f docker-compose.local.yml exec web python manage.py migrate
pause
""",
        is_windows_cmd=True,
    )
    write_file(
        "scripts/scan_inbox.cmd",
        """
@echo off
cd /d "%~dp0.."
docker compose -f docker-compose.local.yml exec web python manage.py shell -c "from apps.ai_pipeline.tasks import scan_inbox_task; print('New files queued:', scan_inbox_task())"
pause
""",
        is_windows_cmd=True,
    )
    write_file(
        "scripts/backup_db.cmd",
        """
@echo off
cd /d "%~dp0.."
if not exist "backups" mkdir backups
for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value') do set datetime=%%I
set stamp=%datetime:~0,8%_%datetime:~8,6%
docker compose -f docker-compose.local.yml exec -T db pg_dump -U docflow_user docflow_db > backups\\docflow_%stamp%.sql
echo Backup saved to backups\\docflow_%stamp%.sql
pause
""",
        is_windows_cmd=True,
    )

    print("[3/4] Updating .env.example and .gitignore...")
    write_file(
        ".env.example",
        """
# --- Core Django Settings ---
DJANGO_ENV=local
DJANGO_SETTINGS_MODULE=settings.local
DEBUG=True
SECRET_KEY=change-me-to-strong-random-secret-key
ALLOWED_HOSTS=*

# --- Host Ports (Safe for parallel projects) ---
HOST_DB_PORT=5433
HOST_REDIS_PORT=6380
HOST_WEB_PORT=8001
HOST_FRONTEND_PORT=3001

# --- PostgreSQL ---
DB_ENGINE=django.db.backends.postgresql
DB_NAME=docflow_db
DB_USER=docflow_user
DB_PASSWORD=docflow_secret_pass
DB_HOST=db
DB_PORT=5432

# --- Redis & Celery ---
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
INBOX_SCAN_INTERVAL_MINUTES=5

# --- Universal AI Contour: hybrid | cloud_only | offline_no_ai ---
AI_EXECUTION_MODE=hybrid
OLLAMA_BASE_URL=http://docker.internal
OLLAMA_MODEL=gemma3:4b

CLOUD_AI_BASE_URL=https://groq.com
CLOUD_AI_API_KEY=
CLOUD_AI_MODEL=qwen/qwen3.8-27b
CLOUD_AI_VISION_ENABLED=False

# --- Open WebUI & External Portals ---
OPENWEBUI_BASE_URL=http://docker.internal
OPENWEBUI_API_KEY=
PORTAL_SACMI_URL=https://sacmi.space
PORTAL_SYSTEM_CERAMICS_URL=https://systemceramics.com
PORTAL_HYPERION_URL=http://localhost:8080

# --- Storage Paths ---
HOST_STORAGE_PATH=D:/DocFlowStorage
BASE_STORAGE_DIR=/app/storage
INBOX_DIR=/app/storage/01_Inbox_Raw
VERIFIED_STORAGE_DIR=/app/storage/02_Verified_Storage
ARCHIVE_DIR=/app/storage/03_Archive
TEMP_DIR=/app/storage/00_Temp
STORAGE_CATEGORIES=01_Technical_Docs,02_Equipment_Manuals,03_Standards_And_Regulations,04_Training_Materials,99_Uncategorized
POST_APPROVE_ACTION=move_to_archive
""",
    )

    gi_path = PROJECT_ROOT / ".gitignore"
    gi_txt = gi_path.read_text(encoding="utf-8") if gi_path.exists() else ""
    for entry in [
        "node_modules/",
        "frontend/dist/",
        "backups/",
        "backend/media/",
        ".vscode/",
    ]:
        if entry not in gi_txt:
            gi_txt += f"\n{entry}"
    gi_path.write_text(gi_txt.strip() + "\n", encoding="utf-8", newline="\n")

    print("[4/4] Generating presentation README.md...")
    write_file(
        "README.md",
        """
# DocFlow AI — Industrial Knowledge & Technical Documentation Hub

**DocFlow AI** — корпоративна гібридна платформа для автоматизованої підготовки, модерації, векторної індексації та інженерного пошуку технічної документації обладнання (мануали, креслення вузлів, регламенти обслуговування).

## Ключові можливості та архітектура

* **Двоконтурна модель безпеки (`HybridAIRouter`):**
  * **Документи з грифом ДСК (`Confidential`)** обробляються виключно у локальному ізольованому контурі через **Ollama (`gemma3:4b`)** без виходу в зовнішню мережу.
  * **Публічні документи (`Public`)** можуть оброблятися через універсальний OpenAI-сумісний API (**Groq**, **OpenRouter**, **Gemini**) або локально, а також у режимі `offline_no_ai`.
* **Витягування тексту та технічних креслень (`PyMuPDF` + Vision):**
  * Автоматичне розпізнавання тексту, генерація української анотації та тегів для багатомовних мануалів (*System Ceramics*, *SACMI*).
  * Детекція векторних креслень і растрових схем із прив'язкою до номера сторінки (`DocumentPage`) для візуального перегляду.
* **Модерація з підтвердженням людиною (Human-in-the-Loop):**
  * Сучасна адмін-панель на базі **Django Unfold** з контролем SHA-256 дублікатів, редагуванням результатів розпізнавання та публікацією в **Open WebUI Knowledge Base** і структурований файловий архів.
* **Робоче місце інженера (`React + TypeScript` + `DRF / Swagger`):**
  * Двопанельний інтерфейс (Split-Screen): повнотекстовий пошук по мануалах і кодах обладнання, контекстний ШІ-асистент із посиланнями на сторінки, галерея креслень вузлів та панель швидких переходів у **SACMI SPACE**, **System Ceramics** і **Гіперіон 2.0**.

## Структура репозиторію

```text
docflow-ai/
├── backend/                 # Django 5 + DRF + Celery + PostgreSQL + Swagger
│   ├── apps/                # Модульні застосунки (users, storage, documents, ai_pipeline, portal)
│   └── settings/            # Розділені налаштування (base, local, prod, celery)
├── frontend/                # Незалежний клієнтський додаток (React + Vite + TypeScript + Nginx)
├── scripts/                 # Щоденні утиліти запуску, міграцій та резервного копіювання
│   └── bootstrap/           # Історичні скрипти розгортання проєкту
├── docs/                    # Архітектурна документація
├── docker-compose.local.yml # Локальний стек (DB, Redis, Web, Worker, Beat, Frontend)
└── docker-compose.prod.yml  # Продакшн-конфігурація
```

## Швидкий старт

1. Скопіюйте шаблон налаштувань та вкажіть свої ключі/шляхи:
   ```bash
   cp .env.example .env
   ```
2. Запустіть контейнери (`scripts/run_local.cmd` на Windows або `./scripts/run_local.sh` на Linux):
   ```bash
   docker compose -f docker-compose.local.yml up -d --build
   ```
3. Створіть адміністратора:
   ```bash
   docker compose -f docker-compose.local.yml exec web python manage.py createsuperuser
   ```

### Точки доступу
* **Робоче місце інженера (Frontend):** `http://localhost:3001/`
* **Панель модерації (Django Unfold Admin):** `http://localhost:8001/admin/`
* **Інтерактивна документація API (Swagger UI):** `http://localhost:8001/api/docs/`
""",
    )
    print("Done! Repository is clean, organized, and ready for GitHub.")


if __name__ == "__main__":
    main()
