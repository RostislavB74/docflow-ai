from django.urls import path
from apps.users.views import SessionLoginView, SessionLogoutView

app_name = "users"

urlpatterns = [
    path("session/", SessionLoginView.as_view(), name="session-login"),
    path("logout/", SessionLogoutView.as_view(), name="session-logout"),
]
