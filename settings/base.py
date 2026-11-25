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
