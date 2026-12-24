import re
from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.views.generic import TemplateView
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.ai_pipeline.services import UniversalAIRouter
from apps.documents.models import Document

from django.views.generic import RedirectView


class EngineerWorkspaceView(RedirectView):
    url = "http://192.168.16.5:8003/"
    permanent = False


class EngineerWorkspaceView(LoginRequiredMixin, TemplateView):
    template_name = "portal/workspace.html"
    login_url = "/admin/login/"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["external_links"] = {
            "sacmi": getattr(settings, "PORTAL_SACMI_URL", "https://sacmi.space"),
            "system_ceramics": getattr(
                settings, "PORTAL_SYSTEM_CERAMICS_URL", "https://systemceramics.com"
            ),
            "hyperion": getattr(settings, "PORTAL_HYPERION_URL", "#"),
        }
        return ctx


def _extract_relevant_pages(text: str, keywords: list[str], max_pages: int = 5) -> str:
    pages = re.split(r"(?=--- Сторінка \d+ ---)", text)
    pages = [p.strip() for p in pages if p.strip()]
    if len(pages) <= 1:
        return text[:7000]

    scored = []
    for p in pages:
        p_low = p.lower()
        score = sum(p_low.count(kw) for kw in keywords if len(kw) >= 3)
        if score > 0:
            scored.append((score, p))

    scored.sort(key=lambda x: x[0], reverse=True)
    selected = [p for _, p in scored[:max_pages]]
    if not selected:
        selected = pages[:3]
    return "\n\n".join(selected)[:9000]


class PortalAskAPIView(APIView):
    def post(self, request):
        question = (request.data.get("question") or "").strip()
        doc_id = request.data.get("document_id")
        if not question:
            return Response(
                {"error": "Введіть запитання."}, status=status.HTTP_400_BAD_REQUEST
            )

        qs = Document.objects.filter(status=Document.Status.APPROVED)
        if not request.user.is_superuser and not getattr(
            request.user, "can_approve_confidential", False
        ):
            qs = qs.exclude(security_level=Document.SecurityLevel.CONFIDENTIAL)

        if doc_id:
            qs = qs.filter(id=doc_id)
        else:
            words = [w for w in question.split() if len(w) >= 3][:4]
            q_filter = Q()
            for w in words:
                q_filter |= (
                    Q(title__icontains=w)
                    | Q(extracted_text__icontains=w)
                    | Q(inventory_code__icontains=w)
                )
            qs = qs.filter(q_filter).distinct()[:3]

        docs = list(qs)
        if not docs:
            return Response(
                {
                    "answer": "У затвердженій базі знань не знайдено документів за вашим запитом.",
                    "sources": [],
                }
            )

        sec_level = (
            "confidential"
            if any(
                d.security_level == Document.SecurityLevel.CONFIDENTIAL for d in docs
            )
            else "public"
        )
        router = UniversalAIRouter(security_level=sec_level)

        if router.target == "offline":
            return Response(
                {
                    "answer": "ШІ-асистент вимкнено (режим offline_no_ai). Перегляньте знайдені документи та схеми у списку.",
                    "sources": [
                        {"id": d.id, "title": d.title, "code": d.inventory_code}
                        for d in docs
                    ],
                }
            )

        kw_prompt = (
            "Extract 6-8 technical search keywords in English and Ukrainian (nouns/verbs stems, lowercase, comma-separated, no explanations) "
            f"for searching an industrial machine manual based on this question: {question}"
        )
        kw_raw = router.generate_text(kw_prompt)
        keywords = [k.strip().lower() for k in kw_raw.split(",") if len(k.strip()) >= 3]
        keywords.extend([w.lower() for w in question.split() if len(w) >= 3])

        context_chunks = []
        for d in docs:
            relevant_text = _extract_relevant_pages(
                d.extracted_text, keywords, max_pages=5
            )
            context_chunks.append(
                f"=== ДОКУМЕНТ: {d.title} (Код: {d.inventory_code or '—'}) ===\n{relevant_text}"
            )

        prompt = (
            "Ти інженерний ШІ-асистент. Дай точну покрокову технічну інструкцію українською мовою на основі наведених сторінок мануалу. "
            "Обов'язково вкажи номери сторінок (наприклад, стор. 34, стор. 39) та позначення вузлів/елементів зі схем.\n\n"
            f"ЗАПИТАННЯ ІНЖЕНЕРА: {question}\n\nЗНАЙДЕНІ СТОРІНКИ З МАНУАЛУ:\n"
            + "\n\n".join(context_chunks)
        )
        answer = router.generate_text(prompt)

        sources = [
            {"id": d.id, "title": d.title, "code": d.inventory_code} for d in docs
        ]
        return Response(
            {"answer": answer, "provider": router.provider_label, "sources": sources}
        )
