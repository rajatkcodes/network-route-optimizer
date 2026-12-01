from rest_framework import mixins, status, viewsets
from rest_framework.response import Response

from network.api.v1.serializers import NodeSerializer
from network.models import Node
from network.services import NodeService


class NodeViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """
    list:
        List every node, oldest first.
    create:
        Create a node. Names are trimmed and unique case-insensitively.
    destroy:
        Delete a node and every edge touching it.
    """

    queryset = Node.objects.all()
    serializer_class = NodeSerializer
    lookup_value_regex = r"\d+"
    service_class = NodeService

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        node = self.service_class().create(serializer.validated_data["name"])
        return Response(self.get_serializer(node).data, status=status.HTTP_201_CREATED)

    def destroy(self, request, *args, **kwargs):
        self.service_class().delete(int(kwargs[self.lookup_field]))
        return Response(status=status.HTTP_204_NO_CONTENT)
