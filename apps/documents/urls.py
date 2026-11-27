from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.documents.views import ApprovedDocumentViewSet

app_name = "documents"

router = DefaultRouter()
router.register(r"approved", ApprovedDocumentViewSet, basename="approved-document")

urlpatterns = [
    path("", include(router.urls)),
]
