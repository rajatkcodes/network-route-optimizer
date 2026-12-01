from django.db import IntegrityError, transaction
from rest_framework.exceptions import NotFound

from network.exceptions import DuplicateNode, NodeNotFound
from network.models import GraphState, Node


class NodeService:
    """Business rules for nodes. Every write bumps the graph revision atomically."""

    def create(self, name: str) -> Node:
        name = name.strip()
        if Node.objects.by_name(name).exists():
            raise DuplicateNode(f"Node '{name}' already exists")
        try:
            with transaction.atomic():
                node = Node.objects.create_with_name(name)
                GraphState.objects.bump()
        except IntegrityError as exc:  # lost a race with a concurrent insert
            raise DuplicateNode(f"Node '{name}' already exists") from exc
        return node

    def delete(self, node_id: int) -> None:
        """Deleting a node cascades to every edge touching it."""
        with transaction.atomic():
            deleted, _ = Node.objects.filter(pk=node_id).delete()
            if not deleted:
                raise NotFound(f"Node {node_id} not found")
            GraphState.objects.bump()

    def resolve(self, name: str) -> Node:
        try:
            return Node.objects.get_by_name(name)
        except Node.DoesNotExist as exc:
            raise NodeNotFound(name.strip()) from exc
