from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def write_file(rel_path: str, content: str) -> None:
    target = PROJECT_ROOT / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))


def main() -> None:
    print("[1/3] Creating apps/portal package structure...")
    for sub in [
        "admin",
        "migrations",
        "models",
        "serializers",
        "services",
        "utils",
        "views",
    ]:
        write_file(f"apps/portal/{sub}/__init__.py", "__all__ = []\n")
    write_file("apps/portal/__init__.py", "")

    write_file(
        "apps/portal/apps.py",
        """
from django.apps import AppConfig


class PortalConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.portal"
    verbose_name = "Робоче місце інженера"
""",
    )

    print("[2/3] Creating Portal Views & AI Ask API...")
    write_file(
        "apps/portal/views/workspace_views.py",
        """
from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.views.generic import TemplateView
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.ai_pipeline.services import UniversalAIRouter
from apps.documents.models import Document


class EngineerWorkspaceView(LoginRequiredMixin, TemplateView):
    template_name = "portal/workspace.html"
    login_url = "/admin/login/"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["external_links"] = {
            "sacmi": getattr(settings, "PORTAL_SACMI_URL", "https://sacmi.space"),
            "system_ceramics": getattr(settings, "PORTAL_SYSTEM_CERAMICS_URL", "https://systemceramics.com"),
            "hyperion": getattr(settings, "PORTAL_HYPERION_URL", "#"),
        }
        return ctx


class PortalAskAPIView(APIView):
    def post(self, request):
        question = (request.data.get("question") or "").strip()
        doc_id = request.data.get("document_id")
        if not question:
            return Response({"error": "Введіть запитання."}, status=status.HTTP_400_BAD_REQUEST)

        qs = Document.objects.filter(status=Document.Status.APPROVED)
        if not request.user.is_superuser and not getattr(request.user, "can_approve_confidential", False):
            qs = qs.exclude(security_level=Document.SecurityLevel.CONFIDENTIAL)

        if doc_id:
            qs = qs.filter(id=doc_id)
        else:
            words = [w for w in question.split() if len(w) >= 3][:4]
            q_filter = Q()
            for w in words:
                q_filter |= Q(title__icontains=w) | Q(extracted_text__icontains=w) | Q(inventory_code__icontains=w)
            qs = qs.filter(q_filter).distinct()[:3]

        docs = list(qs)
        if not docs:
            return Response({"answer": "У затвердженій базі знань не знайдено документів за вашим запитом.", "sources": []})

        context_chunks = []
        sec_level = "public"
        for d in docs:
            if d.security_level == Document.SecurityLevel.CONFIDENTIAL:
                sec_level = "confidential"
            context_chunks.append(f"=== ДОКУМЕНТ: {d.title} (Код: {d.inventory_code or '—'}) ===\\n{d.extracted_text[:4500]}")

        router = UniversalAIRouter(security_level=sec_level)
        if router.target == "offline":
            answer = "ШІ-асистент вимкнено (режим offline_no_ai). Перегляньте знайдені документи та схеми у списку."
        else:
            prompt = (
                "Ти інженерний ШІ-асистент. Дай точну технічну відповідь українською мовою на основі наведених мануалів. "
                "Обов'язково вкажи назву документа та номери сторінок/схем, звідки взято інформацію.\\n\\n"
                f"ЗАПИТАННЯ ІНЖЕНЕРА: {question}\\n\\nМАТЕРІАЛИ З БАЗИ ЗНАНЬ:\\n" + "\\n\\n".join(context_chunks)
            )
            answer = router.generate_text(prompt)

        sources = [{"id": d.id, "title": d.title, "code": d.inventory_code} for d in docs]
        return Response({"answer": answer, "provider": router.provider_label, "sources": sources})
""",
    )

    write_file(
        "apps/portal/views/__init__.py",
        """
from .workspace_views import EngineerWorkspaceView, PortalAskAPIView

__all__ = ["EngineerWorkspaceView", "PortalAskAPIView"]
""",
    )

    write_file(
        "apps/portal/urls.py",
        """
from django.urls import path
from apps.portal.views import EngineerWorkspaceView, PortalAskAPIView

app_name = "portal"

urlpatterns = [
    path("", EngineerWorkspaceView.as_view(), name="workspace"),
    path("api/portal/ask/", PortalAskAPIView.as_view(), name="ask-api"),
]
""",
    )

    print("[3/3] Updating settings/base.py & settings/urls.py...")
    base_path = PROJECT_ROOT / "settings/base.py"
    base_txt = base_path.read_text(encoding="utf-8")
    if "apps.portal.apps.PortalConfig" not in base_txt:
        base_txt = base_txt.replace(
            '"apps.ai_pipeline.apps.AiPipelineConfig",\n',
            '"apps.ai_pipeline.apps.AiPipelineConfig",\n    "apps.portal.apps.PortalConfig",\n',
        )
    if "PORTAL_HYPERION_URL" not in base_txt:
        base_txt += (
            "\n# --- External Portals ---\n"
            'PORTAL_SACMI_URL = os.getenv("PORTAL_SACMI_URL", "https://sacmi.space")\n'
            'PORTAL_SYSTEM_CERAMICS_URL = os.getenv("PORTAL_SYSTEM_CERAMICS_URL", "https://systemceramics.com")\n'
            'PORTAL_HYPERION_URL = os.getenv("PORTAL_HYPERION_URL", "http://192.168.16.5:8002")\n'
        )
    base_path.write_text(base_txt, encoding="utf-8", newline="\n")

    urls_path = PROJECT_ROOT / "settings/urls.py"
    urls_txt = urls_path.read_text(encoding="utf-8")
    urls_txt = urls_txt.replace(
        'path("", RedirectView.as_view(url="/admin/", permanent=False)),',
        'path("", include("apps.portal.urls")),',
    )
    urls_path.write_text(urls_txt, encoding="utf-8", newline="\n")

    print("Done! apps/portal backend & routes configured.")


if __name__ == "__main__":
    main()
