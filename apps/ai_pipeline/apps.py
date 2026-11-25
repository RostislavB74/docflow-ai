from django.apps import AppConfig


class AiPipelineConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.ai_pipeline"
    verbose_name = "ШІ-конвеєр та Open WebUI"

    def ready(self):
        import apps.ai_pipeline.tasks  # noqa: F401
