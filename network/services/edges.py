from decimal import Decimal

from django.db import IntegrityError, transaction
from rest_framework.exceptions import NotFound

from network.exceptions import DuplicateEdge, InvalidEdge
from network.models import Edge, GraphState
from network.services.nodes import NodeService


class EdgeService:
    """Business rules for edges. Every write bumps the graph revision atomically."""

    def __init__(self, node_service: NodeService | None = None):
        self.node_service = node_service or NodeService()

    def create(self, source: str, destination: str, latency: Decimal) -> Edge:
        src = self.node_service.resolve(source)
        dst = self.node_service.resolve(destination)
        if src.pk == dst.pk:
            raise InvalidEdge("Source and destination must be different nodes")
        if Edge.objects.between(src, dst).exists():
            raise DuplicateEdge(f"Edge {src.name} -> {dst.name} already exists")
        try:
            with transaction.atomic():
                edge = Edge.objects.create(source=src, destination=dst, latency=latency)
                GraphState.objects.bump()
        except IntegrityError as exc:  # lost a race with a concurrent insert
            raise DuplicateEdge(f"Edge {src.name} -> {dst.name} already exists") from exc
        return edge

    def delete(self, edge_id: int) -> None:
        with transaction.atomic():
            deleted, _ = Edge.objects.filter(pk=edge_id).delete()
            if not deleted:
                raise NotFound(f"Edge {edge_id} not found")
            GraphState.objects.bump()
