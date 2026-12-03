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
