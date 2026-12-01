from decimal import Decimal

import pytest

from network.models import Edge, GraphState, Node
from tests.network.factories import EdgeFactory, NodeFactory

pytestmark = pytest.mark.django_db


def test_create_with_name_trims_and_sets_key():
    node = Node.objects.create_with_name("  ServerA ")
    assert (node.name, node.name_key) == ("ServerA", "servera")


def test_by_name_is_case_insensitive_and_trimmed():
    node = NodeFactory(name="ServerA")
    assert list(Node.objects.by_name(" serverA ")) == [node]
    assert Node.objects.get_by_name("SERVERA") == node


def test_get_by_name_raises_when_missing():
    with pytest.raises(Node.DoesNotExist):
        Node.objects.get_by_name("ghost")


def test_name_index():
    NodeFactory(name="ServerA")
    NodeFactory(name="ServerB")
    assert Node.objects.name_index() == {"servera": "ServerA", "serverb": "ServerB"}


def test_edge_querysets():
    edge = EdgeFactory(source=NodeFactory(name="A"), destination=NodeFactory(name="B"), latency=Decimal("3"))
    assert list(Edge.objects.between(edge.source, edge.destination)) == [edge]
    assert not Edge.objects.between(edge.destination, edge.source).exists()
    assert list(Edge.objects.adjacency_rows()) == [("A", "B", Decimal("3.000"))]
    assert Edge.objects.with_nodes().get().source.name == "A"


def test_bump_issues_a_new_revision():
    before = GraphState.objects.current_revision()
    after = GraphState.objects.bump()
    assert after != before
    assert GraphState.objects.current_revision() == after


def test_bump_recreates_a_missing_row():
    GraphState.objects.all().delete()
    assert GraphState.objects.current_revision() == ""
    revision = GraphState.objects.bump()
    assert GraphState.objects.current_revision() == revision
