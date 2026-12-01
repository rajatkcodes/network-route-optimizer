from django.urls import include, path
from rest_framework import routers

from routing.api.v1.viewsets import RouteViewSet

router = routers.SimpleRouter(trailing_slash=False)
router.register(r"routes", RouteViewSet, basename="route")

urlpatterns = [
    path("", include(router.urls)),
]
