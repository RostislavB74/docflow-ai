from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def write_file(rel_path: str, content: str) -> None:
    target = PROJECT_ROOT / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))


def main() -> None:
    print("[1/3] Adding drf-spectacular to pyproject.toml and updating settings...")
    pyproj_path = PROJECT_ROOT / "pyproject.toml"
    pyproj_txt = pyproj_path.read_text(encoding="utf-8")
    if "drf-spectacular" not in pyproj_txt:
        pyproj_txt = pyproj_txt.replace(
            'djangorestframework = ">=3.15.0"\n',
            'djangorestframework = ">=3.15.0"\ndrf-spectacular = ">=0.27.0"\n',
        )
        pyproj_path.write_text(pyproj_txt, encoding="utf-8", newline="\n")

    base_path = PROJECT_ROOT / "settings/base.py"
    base_txt = base_path.read_text(encoding="utf-8")
    if "drf_spectacular" not in base_txt:
        base_txt = base_txt.replace(
            '"rest_framework",\n',
            '"rest_framework",\n    "drf_spectacular",\n',
        )
        spectacular_cfg = """
REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
}

SPECTACULAR_SETTINGS = {
    "TITLE": "DocFlow AI — Industrial Knowledge & Spare Parts API",
    "DESCRIPTION": "REST API для модерації техдокументації, схем обладнання, інтеграції з MS Access та робочого місця інженера",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}
"""
        base_txt += "\n" + spectacular_cfg.lstrip("\n")
        base_path.write_text(base_txt, encoding="utf-8", newline="\n")

    write_file(
        "settings/urls.py",
        """
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

urlpatterns = [
    path("", RedirectView.as_view(url="/admin/", permanent=False)),
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    path("api/users/", include("apps.users.urls")),
    path("api/storage/", include("apps.storage.urls")),
    path("api/documents/", include("apps.documents.urls")),
    path("api/pipeline/", include("apps.ai_pipeline.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
""",
    )

    print("[2/3] Creating DocumentPage model & Serializers for schemes gallery...")
    write_file(
        "apps/documents/models/page.py",
        """
from django.db import models
from .document import Document


class DocumentPage(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="pages", verbose_name="Документ")
    page_number = models.PositiveIntegerField("Номер сторінки")
    has_scheme = models.BooleanField("Містить схему / фото", default=False)
    scheme_image = models.ImageField("Зображення сторінки / схеми", upload_to="schemes/%Y/%m/", blank=True, null=True)
    extracted_text = models.TextField("Текст сторінки", blank=True)
    vision_description = models.TextField("Опис схеми (ШІ)", blank=True)

    class Meta:
        verbose_name = "Сторінка / Схема документа"
        verbose_name_plural = "Сторінки та схеми документів"
        ordering = ["document", "page_number"]
        unique_together = ("document", "page_number")

    def __str__(self):
        return f"{self.document.title} — стор. {self.page_number}"
""",
    )

    write_file(
        "apps/documents/models/__init__.py",
        """
from .document import Document
from .page import DocumentPage
from .tag import Tag

__all__ = ["Document", "DocumentPage", "Tag"]
""",
    )

    write_file(
        "apps/documents/serializers/document_serializer.py",
        """
from rest_framework import serializers
from apps.documents.models import Document, DocumentPage


class DocumentPageSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentPage
        fields = ["id", "page_number", "has_scheme", "scheme_image", "vision_description", "extracted_text"]


class DocumentSerializer(serializers.ModelSerializer):
    tags = serializers.SlugRelatedField(many=True, read_only=True, slug_field="name")
    pages = DocumentPageSerializer(many=True, read_only=True)

    class Meta:
        model = Document
        fields = [
            "id", "title", "inventory_code", "security_level", "status",
            "category", "tags", "summary", "uploaded_file", "pages",
            "ai_provider_used", "created_at",
        ]
""",
    )

    write_file(
        "apps/documents/serializers/__init__.py",
        """
from .document_serializer import DocumentPageSerializer, DocumentSerializer

__all__ = ["DocumentSerializer", "DocumentPageSerializer"]
""",
    )

    print("[3/3] Creating REST API Views & URLs for apps/documents...")
    write_file(
        "apps/documents/views/document_views.py",
        """
from django.db.models import Q
from rest_framework import viewsets
from apps.documents.models import Document
from apps.documents.serializers import DocumentSerializer


class ApprovedDocumentViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = DocumentSerializer

    def get_queryset(self):
        qs = Document.objects.filter(status=Document.Status.APPROVED).prefetch_related("tags", "pages")
        user = self.request.user
        if not user.is_superuser and not getattr(user, "can_approve_confidential", False):
            qs = qs.exclude(security_level=Document.SecurityLevel.CONFIDENTIAL)

        q = self.request.query_params.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(inventory_code__icontains=q)
                | Q(summary__icontains=q)
                | Q(extracted_text__icontains=q)
                | Q(tags__name__icontains=q)
            ).distinct()
        return qs
""",
    )

    write_file(
        "apps/documents/views/__init__.py",
        """
from .document_views import ApprovedDocumentViewSet

__all__ = ["ApprovedDocumentViewSet"]
""",
    )

    write_file(
        "apps/documents/urls.py",
        """
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.documents.views import ApprovedDocumentViewSet

app_name = "documents"

router = DefaultRouter()
router.register(r"approved", ApprovedDocumentViewSet, basename="approved-document")

urlpatterns = [
    path("", include(router.urls)),
]
""",
    )

    print("Done! Swagger UI and DocumentPage models/API configured.")


if __name__ == "__main__":
    main()
