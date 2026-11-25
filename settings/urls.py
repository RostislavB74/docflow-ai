from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("", RedirectView.as_view(url="/admin/", permanent=False)),
    path("admin/", admin.site.urls),
    path("api/users/", include("apps.users.urls")),
    path("api/storage/", include("apps.storage.urls")),
    path("api/documents/", include("apps.documents.urls")),
    path("api/pipeline/", include("apps.ai_pipeline.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
