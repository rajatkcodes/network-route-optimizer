from django.urls import include, path
from rest_framework import routers

from network.api.v1.viewsets import EdgeViewSet, NodeViewSet

router = routers.SimpleRouter(trailing_slash=False)
router.register(r"nodes", NodeViewSet, basename="node")
router.register(r"edges", EdgeViewSet, basename="edge")

urlpatterns = [
    path("", include(router.urls)),
]
