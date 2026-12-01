from rest_framework import mixins, status, viewsets
from rest_framework.response import Response

from network.api.v1.serializers import EdgeInputSerializer, EdgeSerializer
from network.models import Edge
from network.services import EdgeService


class EdgeViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """
    list:
        List every edge, oldest first.
    create:
        Create a directed edge between two existing nodes (latency > 0).
    destroy:
        Delete an edge.
    """

    queryset = Edge.objects.with_nodes()
    serializer_class = EdgeSerializer
    lookup_value_regex = r"\d+"
    service_class = EdgeService

    def get_serializer_class(self):
        return EdgeInputSerializer if self.action == "create" else EdgeSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        edge = self.service_class().create(**serializer.validated_data)
        return Response(EdgeSerializer(edge).data, status=status.HTTP_201_CREATED)

    def destroy(self, request, *args, **kwargs):
        self.service_class().delete(int(kwargs[self.lookup_field]))
        return Response(status=status.HTTP_204_NO_CONTENT)
