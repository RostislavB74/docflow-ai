from django.urls import path
from apps.portal.views import EngineerWorkspaceView, PortalAskAPIView

app_name = "portal"

urlpatterns = [
    path("", EngineerWorkspaceView.as_view(), name="workspace"),
    path("api/portal/ask/", PortalAskAPIView.as_view(), name="ask-api"),
]
