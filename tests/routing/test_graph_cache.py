from decimal import Decimal

import pytest

from network.services import EdgeService
from routing.services import graph_cache

pytestmark = pytest.mark.django_db


def test_snapshot_contents(sample_graph):
    snapshot = graph_cache.get()
    assert snapshot.names["servera"] == "ServerA"
    assert snapshot.adjacency["ServerA"] == [("ServerB", Decimal("12.500")), ("ServerD", Decimal("30.000"))]
    assert snapshot.adjacency["ServerD"] == []


def test_cached_until_the_graph_changes(sample_graph, django_assert_num_queries):
    first = graph_cache.get()
    with django_assert_num_queries(1):  # just the revision check
        assert graph_cache.get() is first

    EdgeService().create("ServerC", "ServerA", Decimal(1))
    second = graph_cache.get()
    assert second is not first
    assert ("ServerA", Decimal("1.000")) in second.adjacency["ServerC"]


def test_clear_forces_rebuild(sample_graph):
    first = graph_cache.get()
    graph_cache.clear()
    assert graph_cache.get() is not first
