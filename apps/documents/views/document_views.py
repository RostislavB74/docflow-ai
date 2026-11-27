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
