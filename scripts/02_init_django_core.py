from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def write_file(rel_path: str, content: str) -> None:
    target = PROJECT_ROOT / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))


def main() -> None:
    print("[1/3] Generating manage.py and modular settings/ (base, local, prod, celery)...")
    write_file(
        "manage.py",
        """
#!/usr/bin/env python
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "settings.local")
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
""",
    )

    write_file(
        "settings/__init__.py",
        """
from .celery import app as celery_app

__all__ = ("celery_app",)
""",
    )

    write_file(
        "settings/celery.py",
        """
import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "settings.local")

app = Celery("docflow_ai")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

scan_minutes = int(os.getenv("INBOX_SCAN_INTERVAL_MINUTES", "5"))
app.conf.beat_schedule = {
    "periodic-inbox-scan": {
        "task": "apps.ai_pipeline.tasks.scan_inbox_task",
        "schedule": crontab(minute=f"*/{scan_minutes}"),
    },
}
""",
    )

    write_file(
        "settings/base.py",
        """
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv("SECRET_KEY", "django-insecure-default-key")
ALLOWED_HOSTS = [h.strip() for h in os.getenv("ALLOWED_HOSTS", "*").split(",") if h.strip()]

DJANGO_APPS = [
    "unfold",
    "unfold.contrib.filters",
    "modeltranslation",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "rest_framework",
]

LOCAL_APPS = [
    "apps.users.apps.UsersConfig",
    "apps.storage.apps.StorageConfig",
    "apps.documents.apps.DocumentsConfig",
    "apps.ai_pipeline.apps.AiPipelineConfig",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

AUTH_USER_MODEL = "users.User"

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "settings.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "settings.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": os.getenv("DB_ENGINE", "django.db.backends.postgresql"),
        "NAME": os.getenv("DB_NAME", "docflow_db"),
        "USER": os.getenv("DB_USER", "docflow_user"),
        "PASSWORD": os.getenv("DB_PASSWORD", "docflow_secret_pass"),
        "HOST": os.getenv("DB_HOST", "db"),
        "PORT": os.getenv("DB_PORT", "5432"),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
]

LANGUAGE_CODE = "uk"
LANGUAGES = (
    ("uk", "Українська"),
    ("en", "English"),
)
MODELTRANSLATION_DEFAULT_LANGUAGE = "uk"
TIME_ZONE = "Europe/Kyiv"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Celery & Redis ---
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://redis:6379/0")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://redis:6379/0")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE

# --- Storage Paths ---
BASE_STORAGE_DIR = Path(os.getenv("BASE_STORAGE_DIR", "/app/storage"))
INBOX_DIR = Path(os.getenv("INBOX_DIR", str(BASE_STORAGE_DIR / "01_Inbox_Raw")))
VERIFIED_STORAGE_DIR = Path(os.getenv("VERIFIED_STORAGE_DIR", str(BASE_STORAGE_DIR / "02_Verified_Storage")))
ARCHIVE_DIR = Path(os.getenv("ARCHIVE_DIR", str(BASE_STORAGE_DIR / "03_Archive")))
TEMP_DIR = Path(os.getenv("TEMP_DIR", str(BASE_STORAGE_DIR / "00_Temp")))

STORAGE_CATEGORIES = [
    c.strip() for c in os.getenv(
        "STORAGE_CATEGORIES",
        "01_Technical_Docs,02_Equipment_Manuals,03_Standards_And_Regulations,04_Training_Materials,99_Uncategorized"
    ).split(",") if c.strip()
]
POST_APPROVE_ACTION = os.getenv("POST_APPROVE_ACTION", "move_to_archive")

# --- Hybrid AI Providers (Local DSK vs Cloud Public) ---
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://docker.internal").rstrip("/")
OLLAMA_TEXT_MODEL = os.getenv("OLLAMA_TEXT_MODEL", "gemma3:4b")
OLLAMA_VISION_MODEL = os.getenv("OLLAMA_VISION_MODEL", "gemma3:4b")

CLOUD_AI_ENABLED = os.getenv("CLOUD_AI_ENABLED", "False").lower() in ("true", "1", "yes")
CLOUD_AI_PROVIDER = os.getenv("CLOUD_AI_PROVIDER", "gemini")
CLOUD_AI_API_KEY = os.getenv("CLOUD_AI_API_KEY", "")
CLOUD_AI_MODEL = os.getenv("CLOUD_AI_MODEL", "gemini-2.5-flash")

# --- Open WebUI Search Subsystem ---
OPENWEBUI_BASE_URL = os.getenv("OPENWEBUI_BASE_URL", "http://docker.internal").rstrip("/")
OPENWEBUI_API_KEY = os.getenv("OPENWEBUI_API_KEY", "")

# --- Django Unfold UI ---
UNFOLD = {
    "SITE_TITLE": "DocFlow AI — Адміністрування знань",
    "SITE_HEADER": "DocFlow AI",
    "SITE_SUBHEADER": "Гібридний конвеєр обробки та модерації документації",
    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": False,
}
""",
    )

    write_file(
        "settings/local.py",
        """
from .base import *  # noqa: F403

DEBUG = True
""",
    )

    write_file(
        "settings/prod.py",
        """
from .base import *  # noqa: F403

DEBUG = False
CSRF_COOKIE_SECURE = False
SESSION_COOKIE_SECURE = False
""",
    )

    write_file(
        "settings/urls.py",
        """
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("", RedirectView.as_view(url="/admin/", permanent=False)),
    path("admin/", admin.site.urls),
    path("api/users/", include("apps.users.urls")),
    path("api/storage/", include("apps.storage.urls")),
    path("api/documents/", include("apps.documents.urls")),
    path("api/pipeline/", include("apps.ai_pipeline.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
""",
    )

    write_file(
        "settings/wsgi.py",
        """
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "settings.local")
application = get_wsgi_application()
""",
    )

    print("[2/3] Generating 4 modular apps (users, storage, documents, ai_pipeline)...")
    write_file("apps/__init__.py", "")

    apps = [
        ("users", "UsersConfig", "Користувачі та ролі"),
        ("storage", "StorageConfig", "Сховища та мережеві джерела"),
        ("documents", "DocumentsConfig", "Реєстр та модерація документів"),
                ("ai_pipeline", "AiPipelineConfig", "ШІ-конвеєр та Open WebUI"),
    ]

    subfolders = [
        "admin",
        "management",
        "management/commands",
        "migrations",
        "models",
        "serializers",
        "services",
        "tasks",
        "utils",
        "views",
    ]

    for app_name, class_name, verbose_name in apps:
        write_file(f"apps/{app_name}/__init__.py", "")
        for sub in subfolders:
            write_file(f"apps/{app_name}/{sub}/__init__.py", "__all__ = []\n")

        write_file(
            f"apps/{app_name}/apps.py",
            f"""
from django.apps import AppConfig


class {class_name}(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.{app_name}"
    verbose_name = "{verbose_name}"
""",
        )

        write_file(
            f"apps/{app_name}/urls.py",
            f"""
from django.urls import path

app_name = "{app_name}"

urlpatterns = []
""",
        )

        write_file(
            f"apps/{app_name}/translation.py",
            f"""
# Реєстрація полів моделей застосунку '{app_name}' для django-modeltranslation
""",
        )

    print("[3/3] Creating custom User model and Admin in apps/users...")
    write_file(
        "apps/users/models/user.py",
        """
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Адміністратор системи"
        MODERATOR = "moderator", "Модератор бази знань"
        OPERATOR = "operator", "Оператор завантаження"

    role = models.CharField("Роль у системі", max_length=20, choices=Role.choices, default=Role.MODERATOR)
    department = models.CharField("Підрозділ / Відділ", max_length=150, blank=True)
    can_approve_confidential = models.BooleanField(
        "Дозвіл на модерацію ДСК",
        default=False,
        help_text="Дозволяє переглядати та затверджувати документи з грифом ДСК"
    )

    class Meta:
        verbose_name = "Користувач"
        verbose_name_plural = "Користувачі"

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
""",
    )

    write_file(
        "apps/users/models/__init__.py",
        """
from .user import User

__all__ = ["User"]
""",
    )

    write_file(
        "apps/users/admin/user_admin.py",
        """
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from unfold.admin import ModelAdmin
from apps.users.models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    list_display = ("username", "email", "role", "department", "can_approve_confidential", "is_staff")
    list_filter = ("role", "can_approve_confidential", "is_staff")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Повноваження DocFlow AI", {"fields": ("role", "department", "can_approve_confidential")}),
    )
""",
    )

    write_file(
        "apps/users/admin/__init__.py",
        """
from .user_admin import UserAdmin

__all__ = ["UserAdmin"]
""",
    )

    print("Done! Modular Django core and 4 apps created successfully.")


if __name__ == "__main__":
    main()
