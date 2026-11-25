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
