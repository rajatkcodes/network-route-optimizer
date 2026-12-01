"""The integrity rules live in MySQL too; these prove the database enforces them
even when the service layer is bypassed (e.g. by two racing requests)."""

from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction

from network.models import Edge, GraphState, Node
from tests.network.factories import EdgeFactory, NodeFactory

pytestmark = pytest.mark.django_db


def test_str_representations():
    edge = EdgeFactory(latency=Decimal("2.5"))
    assert str(edge.source) == edge.source.name
    assert str(edge) == f"{edge.source_id} -> {edge.destination_id} (2.5)"
    assert str(GraphState.objects.get()) == GraphState.objects.current_revision()


def test_timestamps_are_set():
    node = NodeFactory()
    assert node.created_at is not None and node.updated_at is not None


def test_name_key_is_unique():
    NodeFactory(name="ServerA")
    with pytest.raises(IntegrityError), transaction.atomic():
        NodeFactory(name="SERVERA")


def test_edge_direction_is_unique():
    edge = EdgeFactory()
    with pytest.raises(IntegrityError), transaction.atomic():
        EdgeFactory(source=edge.source, destination=edge.destination)


def test_reverse_edge_is_allowed():
    edge = EdgeFactory()
    assert EdgeFactory(source=edge.destination, destination=edge.source).pk


def test_self_loop_is_rejected_by_the_database():
    node = NodeFactory()
    with pytest.raises(IntegrityError), transaction.atomic():
        EdgeFactory(source=node, destination=node)


@pytest.mark.parametrize("latency", [Decimal("0"), Decimal("-1.5")])
def test_non_positive_latency_is_rejected_by_the_database(latency):
    with pytest.raises(IntegrityError), transaction.atomic():
        EdgeFactory(latency=latency)


def test_deleting_a_node_cascades_to_its_edges():
    edge = EdgeFactory()
    edge.source.delete()
    assert not Edge.objects.exists()
    assert Node.objects.count() == 1


def test_graph_state_is_seeded_by_migration():
    assert len(GraphState.objects.current_revision()) == 32
