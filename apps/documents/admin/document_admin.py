from django.contrib import admin, messages
from django.utils.html import format_html
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display
from apps.ai_pipeline.tasks import process_document_task, publish_document_task
from apps.documents.models import Document, DocumentPage, Tag

@admin.register(Tag)
class TagAdmin(ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


class DocumentPageInline(TabularInline):
    model = DocumentPage
    extra = 0
    fields = ("page_number", "image_preview", "vision_description")
    readonly_fields = ("page_number", "image_preview")

    def image_preview(self, obj):
        if obj.scheme_image:
            return format_html(
                '<a href="{0}" target="_blank"><img src="{0}" style="max-height:110px; border-radius:6px;" /></a>',
                obj.scheme_image.url,
            )
        return "—"

    image_preview.short_description = "Схема / Креслення"


@admin.register(Document)
class DocumentAdmin(ModelAdmin):
    list_display = ("title", "inventory_code", "show_security_badge", "show_status_badge", "category", "ai_provider_used")
    list_filter = ("status", "security_level", "category", "created_at")
    search_fields = ("title", "inventory_code", "summary")
    filter_horizontal = ("tags",)
    readonly_fields = ("file_hash", "verified_storage_path", "openwebui_file_id", "ai_provider_used", "moderated_by", "created_at", "updated_at")
    actions = ["action_queue_processing", "action_approve_and_publish", "action_reject"]
    inlines = [DocumentPageInline]
    fieldsets = (
        ("Реєстраційні дані та гриф доступу", {"fields": ("title", "inventory_code", "security_level", "category", "status", "tags")}),
        ("Джерела та сховище", {"fields": ("uploaded_file", "source", "source_path", "verified_storage_path", "file_hash")}),
        ("Результати ШІ (Модерація та редагування)", {"fields": ("summary", "extracted_text")}),
        ("Аудит системи", {"classes": ("collapse",), "fields": ("ai_provider_used", "openwebui_file_id", "moderated_by", "processing_log", "created_at", "updated_at")}),
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not request.user.is_superuser and not getattr(request.user, "can_approve_confidential", False):
            return qs.exclude(security_level=Document.SecurityLevel.CONFIDENTIAL)
        return qs

    @display(description="Гриф", label={Document.SecurityLevel.CONFIDENTIAL: "danger", Document.SecurityLevel.PUBLIC: "info"})
    def show_security_badge(self, obj):
        return obj.security_level, obj.get_security_level_display()

    @display(
        description="Статус",
        label={
            Document.Status.NEW: "info",
            Document.Status.PROCESSING: "warning",
            Document.Status.PENDING_REVIEW: "warning",
            Document.Status.APPROVED: "success",
            Document.Status.REJECTED: "danger",
            Document.Status.ERROR: "danger",
        },
    )
    def show_status_badge(self, obj):
        return obj.status, obj.get_status_display()

    @admin.action(description="1. Відправити в чергу ШІ-обробки (Celery)")
    def action_queue_processing(self, request, queryset):
        for doc in queryset:
            process_document_task.delay(doc.id)
        self.message_user(request, f"Поставлено в чергу Celery: {queryset.count()}", level=messages.SUCCESS)

    @admin.action(description="2. Затвердити та опублікувати у Storage + Open WebUI")
    def action_approve_and_publish(self, request, queryset):
        count = 0
        for doc in queryset:
            if not doc.extracted_text.strip():
                self.message_user(request, f"'{doc.title}' ще не оброблений.", level=messages.WARNING)
                continue
            doc.moderated_by = request.user
            doc.save(update_fields=["moderated_by"])
            publish_document_task.delay(doc.id)
            count += 1
        if count:
            self.message_user(request, f"Відправлено на публікацію: {count}", level=messages.SUCCESS)

    @admin.action(description="3. Відхилити документи")
    def action_reject(self, request, queryset):
        updated = queryset.update(status=Document.Status.REJECTED, moderated_by=request.user)
        self.message_user(request, f"Відхилено: {updated}", level=messages.INFO)
