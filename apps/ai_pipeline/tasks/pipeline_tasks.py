from pathlib import Path
from celery import shared_task
from django.conf import settings
from django.core.files.base import ContentFile
from apps.ai_pipeline.services import process_document_file, upload_to_openwebui
from apps.documents.models import Document, DocumentPage, Tag
from apps.storage.models import StorageSource
from apps.storage.services import archive_source_file, move_to_verified
from apps.storage.utils import compute_sha256

@shared_task(name="apps.ai_pipeline.tasks.process_document_task")
def process_document_task(document_id: int) -> str:
    doc = Document.objects.get(id=document_id)
    target = None
    if doc.uploaded_file:
        target = Path(doc.uploaded_file.path)
    elif doc.source_path:
        target = Path(doc.source_path)

    if not target or not target.is_file():
        doc.status = Document.Status.ERROR
        doc.processing_log = f"Файл не вказано або не знайдено: {target}"
        doc.save()
        return "File not found"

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
        doc.pages.all().delete()
        for p_item in res.get("pages", []):
            page_obj = DocumentPage(
                document=doc,
                page_number=p_item["page_number"],
                has_scheme=p_item["has_scheme"],
                extracted_text=p_item["extracted_text"],
                vision_description=p_item["vision_description"],
            )
            img_name = f"doc_{doc.id}_page_{p_item['page_number']}.png"
            page_obj.scheme_image.save(img_name, ContentFile(p_item["image_bytes"]), save=False)
            page_obj.save()
        return f"Processed: {doc.title}"
    
    except Exception as exc:
        doc.status = Document.Status.ERROR
        doc.processing_log = str(exc)
        doc.save()
        raise


@shared_task(name="apps.ai_pipeline.tasks.publish_document_task")
def publish_document_task(document_id: int) -> str:
    doc = Document.objects.get(id=document_id)
    subfolder = doc.category.folder_name if doc.category else "99_Uncategorized"
    safe_name = "".join(c if c.isalnum() or c in ("-", "_", " ") else "_" for c in doc.title).strip()
    tag_list = ", ".join(doc.tags.values_list("name", flat=True))

    header = (
        f"НАЗВА: {doc.title}\nКОД: {doc.inventory_code or '—'}\n"
        f"ГРИФ: {doc.get_security_level_display()}\nТЕГИ: {tag_list}\n"
        f"АНОТАЦІЯ: {doc.summary}\n{'=' * 50}\n\n"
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


@shared_task(name="apps.ai_pipeline.tasks.scan_inbox_task")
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
