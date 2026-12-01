from django.urls import include, path
from rest_framework import routers

from history.api.v1.viewsets import RouteHistoryViewSet

router = routers.SimpleRouter(trailing_slash=False)
router.register(r"routes/history", RouteHistoryViewSet, basename="route-history")

urlpatterns = [
    path("", include(router.urls)),
]
