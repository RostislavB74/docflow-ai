import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def write_file(rel_path: str, content: str) -> None:
    target = PROJECT_ROOT / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))


def main() -> None:
    print("[1/4] Cleaning old folders and creating directory structure...")
    for old in ["apps", "config", "settings", "nginx", "docs", "fixtures", "static", "templates"]:
        old_path = PROJECT_ROOT / old
        if old_path.exists():
            shutil.rmtree(old_path)

    dirs = [
        ".github/workflows",
        "apps",
        "docs",
        "fixtures",
        "media",
        "nginx",
        "scripts",
        "settings",
        "static",
        "templates",
    ]
    for d in dirs:
        (PROJECT_ROOT / d).mkdir(parents=True, exist_ok=True)

    print("[2/4] Generating .gitignore, .dockerignore and .env.example...")
    write_file(
        ".gitignore",
        """
.venv/
__pycache__/
*.py[cod]
db.sqlite3
.env
media/
staticfiles/
backups/
.vscode/
.idea/
celerybeat-schedule*
""",
    )

    write_file(
        ".dockerignore",
        """
.git
.github
.venv
__pycache__
*.py[cod]
.env
db.sqlite3
media
staticfiles
backups
docs
.vscode
""",
    )

    write_file(
        ".env.example",
        """
# --- Core Django Settings ---
DJANGO_ENV=local
DJANGO_SETTINGS_MODULE=settings.local
DEBUG=True
SECRET_KEY=change-me-to-strong-random-secret-key
ALLOWED_HOSTS=*

# Service Ports
WEB_PORT=8000
NGINX_PORT=8080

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

# --- Local AI Contour (For Confidential / DSK documents) ---
OLLAMA_BASE_URL=http://docker.internal
OLLAMA_TEXT_MODEL=gemma3:4b
OLLAMA_VISION_MODEL=gemma3:4b

# --- Cloud AI Contour (Optional, for Public documents) ---
CLOUD_AI_ENABLED=False
CLOUD_AI_PROVIDER=gemini
CLOUD_AI_API_KEY=
CLOUD_AI_MODEL=gemini-2.5-flash

# --- Open WebUI Search Subsystem ---
OPENWEBUI_BASE_URL=http://docker.internal
OPENWEBUI_API_KEY=

# --- Storage & Network Paths (No hardcoded IPs) ---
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

    print("[3/4] Generating pyproject.toml and ruff.toml...")
    write_file(
        "pyproject.toml",
        """
[tool.poetry]
name = "docflow-ai"
version = "0.2.0"
description = "Enterprise AI Document Processing, Moderation and Hybrid Knowledge Pipeline"
authors = ["Rostyslav"]
package-mode = false

[tool.poetry.dependencies]
python = "^3.11"
django = ">=5.0,<6.0"
django-unfold = ">=0.40.0"
djangorestframework = ">=3.15.0"
django-modeltranslation = ">=0.19.0"
python-dotenv = ">=1.0.1"
requests = ">=2.31.0"
pymupdf = ">=1.24.0"
pillow = ">=10.0.0"
psycopg = {extras = ["binary"], version = ">=3.1.0"}
celery = {extras = ["redis"], version = ">=5.4.0"}
redis = ">=5.0.0"
gunicorn = ">=22.0.0"

[tool.poetry.group.dev.dependencies]
ruff = ">=0.5.0"

[build-system]
requires = ["poetry-core"]
build-backend = "poetry.core.masonry.api"
""",
    )

    write_file(
        "ruff.toml",
        """
line-length = 120
target-version = "py311"
exclude = ["migrations", ".venv"]

[lint]
select = ["E", "F", "I", "UP"]
""",
    )

    print("[4/4] Generating Dockerfile, entrypoint.sh, Nginx and Docker Compose...")
    write_file(
        "Dockerfile",
        """
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \\
    PYTHONUNBUFFERED=1 \\
    POETRY_VERSION=1.8.3 \\
    POETRY_VIRTUALENVS_CREATE=false

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \\
    build-essential \\
    libpq-dev \\
    poppler-utils \\
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir poetry==$POETRY_VERSION

COPY pyproject.toml poetry.lock* ./
RUN poetry install --no-interaction --no-ansi --only main

COPY . .
RUN chmod +x /app/entrypoint.sh

ENTRYPOINT ["/app/entrypoint.sh"]
""",
    )

    write_file(
        "entrypoint.sh",
        """
#!/bin/sh
set -e

if [ "$SERVICE_ROLE" = "worker" ]; then
    echo "Starting Celery Worker..."
    exec celery -A settings worker -l info --concurrency=2
elif [ "$SERVICE_ROLE" = "beat" ]; then
    echo "Starting Celery Beat Scheduler..."
    exec celery -A settings beat -l info
else
    echo "Applying database migrations..."
    python manage.py migrate --noinput
    echo "Initializing storage directories..."
    python manage.py init_workspace

    if [ "$DJANGO_ENV" = "prod" ]; then
        echo "Collecting static files..."
        python manage.py collectstatic --noinput
        exec gunicorn settings.wsgi:application -c gunicorn_config.py
    else
        exec python manage.py runserver 0.0.0.0:8000
    fi
fi
""",
    )

    write_file(
        "gunicorn_config.py",
        """
bind = "0.0.0.0:8000"
workers = 3
timeout = 120
accesslog = "-"
errorlog = "-"
""",
    )

    write_file(
        "nginx/default.conf",
        """
upstream docflow_web {
    server web:8000;
}

server {
    listen 80;
    client_max_body_size 150M;

    location /static/ {
        alias /app/staticfiles/;
    }

    location /media/ {
        alias /app/media/;
    }

    location / {
        proxy_pass http://docflow_web;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
""",
    )

    write_file(
        "docker-compose.local.yml",
        """
services:
  db:
    image: postgres:16-alpine
    container_name: docflow-db-local
    restart: unless-stopped
    env_file: .env
    environment:
      POSTGRES_DB: ${DB_NAME:-docflow_db}
      POSTGRES_USER: ${DB_USER:-docflow_user}
      POSTGRES_PASSWORD: ${DB_PASSWORD:-docflow_secret_pass}
    ports:
      - "${DB_PORT:-5432}:5432"
    volumes:
      - docflow_pgdata_local:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    container_name: docflow-redis-local
    restart: unless-stopped
    ports:
      - "6379:6379"

  web:
    build: .
    container_name: docflow-web-local
    restart: unless-stopped
    env_file: .env
    environment:
      DJANGO_ENV: local
      DJANGO_SETTINGS_MODULE: settings.local
      SERVICE_ROLE: web
    ports:
      - "${WEB_PORT:-8000}:8000"
    extra_hosts:
      - "host.docker.internal:host-gateway"
    volumes:
      - .:/app
      - ${HOST_STORAGE_PATH:-D:/DocFlowStorage}:/app/storage
    depends_on:
      - db
      - redis

  celery_worker:
    build: .
    container_name: docflow-worker-local
    restart: unless-stopped
    env_file: .env
    environment:
      DJANGO_ENV: local
      DJANGO_SETTINGS_MODULE: settings.local
      SERVICE_ROLE: worker
    extra_hosts:
      - "host.docker.internal:host-gateway"
    volumes:
      - .:/app
      - ${HOST_STORAGE_PATH:-D:/DocFlowStorage}:/app/storage
    depends_on:
      - db
      - redis

  celery_beat:
    build: .
    container_name: docflow-beat-local
    restart: unless-stopped
    env_file: .env
    environment:
      DJANGO_ENV: local
      DJANGO_SETTINGS_MODULE: settings.local
      SERVICE_ROLE: beat
    volumes:
      - .:/app
    depends_on:
      - db
      - redis

volumes:
  docflow_pgdata_local:
""",
    )

    write_file(
        "docker-compose.yml",
        """
services:
  db:
    image: postgres:16-alpine
    container_name: docflow-db-prod
    restart: always
    env_file: .env
    environment:
      POSTGRES_DB: ${DB_NAME}
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - docflow_pgdata_prod:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    container_name: docflow-redis-prod
    restart: always

  web:
    build: .
    container_name: docflow-web-prod
    restart: always
    env_file: .env
    environment:
      DJANGO_ENV: prod
      DJANGO_SETTINGS_MODULE: settings.prod
      SERVICE_ROLE: web
    extra_hosts:
      - "host.docker.internal:host-gateway"
    volumes:
      - static_volume:/app/staticfiles
      - media_volume:/app/media
      - ${HOST_STORAGE_PATH:-/data/docflow_storage}:/app/storage
    depends_on:
      - db
      - redis

  celery_worker:
    build: .
    container_name: docflow-worker-prod
    restart: always
    env_file: .env
    environment:
      DJANGO_ENV: prod
      DJANGO_SETTINGS_MODULE: settings.prod
      SERVICE_ROLE: worker
    extra_hosts:
      - "host.docker.internal:host-gateway"
    volumes:
      - media_volume:/app/media
      - ${HOST_STORAGE_PATH:-/data/docflow_storage}:/app/storage
    depends_on:
      - db
      - redis

  celery_beat:
    build: .
    container_name: docflow-beat-prod
    restart: always
    env_file: .env
    environment:
      DJANGO_ENV: prod
      DJANGO_SETTINGS_MODULE: settings.prod
      SERVICE_ROLE: beat
    depends_on:
      - db
      - redis

  nginx:
    image: nginx:1.27-alpine
    container_name: docflow-nginx-prod
    restart: always
    ports:
      - "${NGINX_PORT:-8080}:80"
    volumes:
      - ./nginx/default.conf:/etc/nginx/conf.d/default.conf:ro
      - static_volume:/app/staticfiles:ro
      - media_volume:/app/media:ro
    depends_on:
      - web

volumes:
  docflow_pgdata_prod:
  static_volume:
  media_volume:
""",
    )

    print("Done! Architecture files created successfully.")


if __name__ == "__main__":
    main()