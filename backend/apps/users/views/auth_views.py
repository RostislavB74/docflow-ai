from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView


class SessionLoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        get_token(request)
        if request.user.is_authenticated:
            return Response({
                "authenticated": True,
                "username": request.user.username,
                "is_staff": request.user.is_staff,
                "can_approve_confidential": getattr(request.user, "can_approve_confidential", False),
            })
        return Response({"authenticated": False})

    def post(self, request):
        username = (request.data.get("username") or "").strip()
        password = request.data.get("password") or ""
        user = authenticate(request, username=username, password=password)
        if user is None:
            return Response({"error": "Невірний логін або пароль."}, status=status.HTTP_401_UNAUTHORIZED)
        login(request, user)
        return Response({
            "authenticated": True,
            "username": user.username,
            "is_staff": user.is_staff,
            "can_approve_confidential": getattr(user, "can_approve_confidential", False),
        })


class SessionLogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response({"authenticated": False})
