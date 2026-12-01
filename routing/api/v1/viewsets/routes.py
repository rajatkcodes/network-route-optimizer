from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from routing.api.v1.serializers import RouteQuerySerializer, RouteSerializer
from routing.services import RouteService


class RouteViewSet(viewsets.ViewSet):
    """
    shortest:
        Lowest-latency path between two nodes; ``{"total_latency", "path"}``.
        POST rather than GET because the call has a side effect: it is recorded
        in route history.
    """

    service_class = RouteService

    @action(detail=False, methods=["post"], url_path="shortest")
    def shortest(self, request):
        query = RouteQuerySerializer(data=request.data)
        query.is_valid(raise_exception=True)
        route = self.service_class().find_shortest(**query.validated_data)
        return Response(RouteSerializer(route).data)
