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
            context_chunks.append(f"=== ДОКУМЕНТ: {d.title} (Код: {d.inventory_code or '—'}) ===\n{d.extracted_text[:4500]}")

        router = UniversalAIRouter(security_level=sec_level)
        if router.target == "offline":
            answer = "ШІ-асистент вимкнено (режим offline_no_ai). Перегляньте знайдені документи та схеми у списку."
        else:
            prompt = (
                "Ти інженерний ШІ-асистент. Дай точну технічну відповідь українською мовою на основі наведених мануалів. "
                "Обов'язково вкажи назву документа та номери сторінок/схем, звідки взято інформацію.\n\n"
                f"ЗАПИТАННЯ ІНЖЕНЕРА: {question}\n\nМАТЕРІАЛИ З БАЗИ ЗНАНЬ:\n" + "\n\n".join(context_chunks)
            )
            answer = router.generate_text(prompt)

        sources = [{"id": d.id, "title": d.title, "code": d.inventory_code} for d in docs]
        return Response({"answer": answer, "provider": router.provider_label, "sources": sources})
