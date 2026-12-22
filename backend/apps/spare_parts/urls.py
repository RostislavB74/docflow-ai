from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.spare_parts.views import PurchaseOrderViewSet, SparePartViewSet

app_name = "spare_parts"
router = DefaultRouter()
router.register(r"parts", SparePartViewSet, basename="spare-part")
router.register(r"orders", PurchaseOrderViewSet, basename="purchase-order")
urlpatterns = [path("", include(router.urls))]
