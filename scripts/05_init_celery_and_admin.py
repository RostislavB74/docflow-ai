from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def write_file(rel_path: str, content: str) -> None:
    target = PROJECT_ROOT / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))


def main() -> None:
    print("[1/3] Creating SHA-256 hashing utility in apps/storage/utils...")
    write_file(
        "apps/storage/utils/hashing.py",
        """
import hashlib
from pathlib import Path


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()
""",
    )
    write_file(
        "apps/storage/utils/__init__.py",
        """
from .hashing import compute_sha256

__all__ = ["compute_sha256"]
""",
    )

    print("[2/3] Creating Celery tasks in apps/ai_pipeline/tasks...")
    write_file(
        "apps/ai_pipeline/tasks/pipeline_tasks.py",
        """
from pathlib import Path
from celery import shared_task
from django.conf import settings
from apps.ai_pipeline.services import process_document_file, upload_to_openwebui
from apps.documents.models import Document, Tag
from apps.storage.models import StorageSource
from apps.storage.services import archive_source_file, move_to_verified
from apps.storage.utils import compute_sha256


@shared_task
def process_document_task(document_id: int) -> str:
    doc = Document.objects.get(id=document_id)
    target = Path(doc.uploaded_file.path) if doc.uploaded_file else Path(doc.source_path)
    if not target.exists():
        doc.status = Document.Status.ERROR
        doc.processing_log = f"Файл не знайдено: {target}"
        doc.save()
        return "File not found"

    doc.status = Document.Status.PROCESSING
    doc.save(update_fields=["status"])

    try:
        if not doc.file_hash:
            doc.file_hash = compute_sha256(target)
        res = process_document_file(target, doc.security_level)
        doc.extracted_text = res["extracted_text"]
        doc.summary = res["summary"]
        doc.ai_provider_used = res["provider"]
        doc.status = Document.Status.PENDING_REVIEW
        doc.processing_log = ""
        doc.save()

        doc.tags.clear()
        for tag_name in res["tags"]:
            tag_obj, _ = Tag.objects.get_or_create(name=tag_name.lower())
            doc.tags.add(tag_obj)
        return f"Processed: {doc.title}"
    except Exception as exc:
        doc.status = Document.Status.ERROR
        doc.processing_log = str(exc)
        doc.save()
        raise


@shared_task
def publish_document_task(document_id: int) -> str:
    doc = Document.objects.get(id=document_id)
    subfolder = doc.category.folder_name if doc.category else "99_Uncategorized"
    safe_name = "".join(c if c.isalnum() or c in ("-", "_", " ") else "_" for c in doc.title).strip()
    tag_list = ", ".join(doc.tags.values_list("name", flat=True))

    header = (
        f"НАЗВА: {doc.title}\\nКОД: {doc.inventory_code or '—'}\\n"
        f"ГРИФ: {doc.get_security_level_display()}\\nТЕГИ: {tag_list}\\n"
        f"АНОТАЦІЯ: {doc.summary}\\n{'=' * 50}\\n\\n"
    )
    out_path = move_to_verified(header + doc.extracted_text, f"{safe_name}_{doc.id}.txt", subfolder)
    doc.verified_storage_path = str(out_path)

    if doc.source_path:
        doc.source_path = archive_source_file(doc.source_path)

    collection_id = doc.category.openwebui_collection_id if doc.category else ""
    doc.openwebui_file_id = upload_to_openwebui(out_path, collection_id)
    doc.status = Document.Status.APPROVED
    doc.save()
    return f"Published: {doc.title}"


@shared_task
def scan_inbox_task() -> int:
    allowed = {".pdf", ".txt", ".md"}
    folders = [(settings.INBOX_DIR, True, None)]
    for src in StorageSource.objects.filter(is_active=True):
        folders.append((Path(src.path), src.default_confidential, src))

    queued = 0
    for folder, is_conf, src_obj in folders:
        if not folder.exists():
            continue
        for f in folder.iterdir():
            if not f.is_file() or f.suffix.lower() not in allowed:
                continue
            f_hash = compute_sha256(f)
            if Document.objects.filter(file_hash=f_hash).exists():
                continue
            sec = Document.SecurityLevel.CONFIDENTIAL if is_conf else Document.SecurityLevel.PUBLIC
            doc = Document.objects.create(
                title=f.stem, source_path=str(f), file_hash=f_hash,
                security_level=sec, source=src_obj, status=Document.Status.NEW,
            )
            process_document_task.delay(doc.id)
            queued += 1
    return queued
""",
    )
    write_file(
        "apps/ai_pipeline/tasks/__init__.py",
        """
from .pipeline_tasks import process_document_task, publish_document_task, scan_inbox_task

__all__ = ["process_document_task", "publish_document_task", "scan_inbox_task"]
""",
    )

    print("[3/3] Creating Unfold Admin for apps/documents...")
    write_file(
        "apps/documents/admin/document_admin.py",
        """
from django.contrib import admin, messages
from unfold.admin import ModelAdmin
from unfold.decorators import display
from apps.ai_pipeline.tasks import process_document_task, publish_document_task
from apps.documents.models import Document, Tag


@admin.register(Tag)
class TagAdmin(ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(Document)
class DocumentAdmin(ModelAdmin):
    list_display = ("title", "inventory_code", "show_security_badge", "show_status_badge", "category", "ai_provider_used")
    list_filter = ("status", "security_level", "category", "created_at")
    search_fields = ("title", "inventory_code", "summary")
    filter_horizontal = ("tags",)
    readonly_fields = ("file_hash", "verified_storage_path", "openwebui_file_id", "ai_provider_used", "moderated_by", "created_at", "updated_at")
    actions = ["action_queue_processing", "action_approve_and_publish", "action_reject"]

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
""",
    )
    write_file(
        "apps/documents/admin/__init__.py",
        """
from .document_admin import DocumentAdmin, TagAdmin

__all__ = ["DocumentAdmin", "TagAdmin"]
""",
    )
    print("Done! Celery tasks and Unfold DocumentAdmin created successfully.")


if __name__ == "__main__":
    main()
