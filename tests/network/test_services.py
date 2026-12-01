from decimal import Decimal

import pytest
from rest_framework.exceptions import NotFound

from network.exceptions import DuplicateEdge, DuplicateNode, InvalidEdge, NodeNotFound
from network.managers import EdgeQuerySet, NodeQuerySet
from network.models import Edge, GraphState, Node
from network.services import EdgeService, NodeService
from tests.network.factories import EdgeFactory, NodeFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def revision():
    return GraphState.objects.current_revision


class TestNodeService:
    def test_create_bumps_revision(self, revision):
        before = revision()
        node = NodeService().create(" ServerA ")
        assert node.name == "ServerA"
        assert revision() != before

    def test_duplicate_is_rejected(self):
        NodeService().create("ServerA")
        with pytest.raises(DuplicateNode, match="Node 'servera' already exists"):
            NodeService().create("servera")

    def test_concurrent_duplicate_maps_integrity_error(self, monkeypatch):
        """Simulates losing the race: the exists() check passes, the unique index fires."""
        NodeFactory(name="ServerA")
        monkeypatch.setattr(NodeQuerySet, "by_name", lambda self, name: self.none())
        with pytest.raises(DuplicateNode):
            NodeService().create("ServerA")

    def test_delete_bumps_revision(self, revision):
        node = NodeFactory()
        before = revision()
        NodeService().delete(node.pk)
        assert not Node.objects.exists()
        assert revision() != before

    def test_delete_missing(self):
        with pytest.raises(NotFound, match="Node 999 not found"):
            NodeService().delete(999)

    def test_resolve(self):
        node = NodeFactory(name="ServerA")
        assert NodeService().resolve("servera") == node
        with pytest.raises(NodeNotFound):
            NodeService().resolve(" ghost ")


class TestEdgeService:
    @pytest.fixture(autouse=True)
    def nodes(self):
        NodeFactory(name="ServerA")
        NodeFactory(name="ServerB")

    def test_create_bumps_revision(self, revision):
        before = revision()
        edge = EdgeService().create("servera", "SERVERB", Decimal("12.5"))
        assert (edge.source.name, edge.destination.name, edge.latency) == ("ServerA", "ServerB", Decimal("12.5"))
        assert revision() != before

    def test_unknown_node(self):
        with pytest.raises(NodeNotFound, match="ServerZ"):
            EdgeService().create("ServerA", "ServerZ", Decimal(1))

    def test_self_loop(self):
        with pytest.raises(InvalidEdge):
            EdgeService().create("ServerA", "servera", Decimal(1))

    def test_duplicate(self):
        EdgeService().create("ServerA", "ServerB", Decimal(1))
        with pytest.raises(DuplicateEdge, match="ServerA -> ServerB"):
            EdgeService().create("ServerA", "ServerB", Decimal(2))

    def test_concurrent_duplicate_maps_integrity_error(self, monkeypatch):
        EdgeService().create("ServerA", "ServerB", Decimal(1))
        monkeypatch.setattr(EdgeQuerySet, "between", lambda self, s, d: self.none())
        with pytest.raises(DuplicateEdge):
            EdgeService().create("ServerA", "ServerB", Decimal(2))

    def test_delete(self, revision):
        edge = EdgeFactory(source=Node.objects.get_by_name("ServerA"), destination=Node.objects.get_by_name("ServerB"))
        before = revision()
        EdgeService().delete(edge.pk)
        assert not Edge.objects.exists()
        assert revision() != before
        with pytest.raises(NotFound):
            EdgeService().delete(edge.pk)
