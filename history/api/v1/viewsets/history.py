from rest_framework import viewsets
from rest_framework.response import Response

from history.api.v1.serializers import HistoryQuerySerializer, RouteHistorySerializer
from history.services import HistoryService


class RouteHistoryViewSet(viewsets.ViewSet):
    """
    list:
        Route lookups, newest first. Filters: ``source``, ``destination``,
        ``date_from``, ``date_to`` (ISO-8601); paging: ``limit`` (default 50,
        max 500) and ``offset``.
    """

    service_class = HistoryService

    def list(self, request):
        params = HistoryQuerySerializer(data=request.query_params)
        params.is_valid(raise_exception=True)
        entries = self.service_class().query(**params.validated_data)
        return Response(RouteHistorySerializer(entries, many=True).data)
