from decimal import Decimal

import pytest
from hypothesis import settings as hypothesis_settings
from rest_framework.test import APIClient

from database import db_handler
from network.services import EdgeService, NodeService
from routing.services import graph_cache as cache

# No example database on disk: the suite runs in a container on a bind mount.
hypothesis_settings.register_profile("default", database=None, deadline=None)
hypothesis_settings.load_profile("default")

TEST_MONGO_DB = "test_routes"


@pytest.fixture(autouse=True)
def mongo_db(settings):
    """Real MongoDB (from docker compose), isolated per test: a dedicated test
    database whose collections are emptied after every test (indexes are kept)."""
    settings.MONGO_DB_NAME = TEST_MONGO_DB
    database = db_handler.history_db
    yield database
    for name in database.list_collection_names():
        database[name].delete_many({})


@pytest.fixture(autouse=True)
def graph_cache():
    """The graph cache is process-wide: start every test cold."""
    cache.clear()
    yield cache
    cache.clear()


@pytest.fixture
def api_client(db):  # pylint: disable=unused-argument
    return APIClient()


@pytest.fixture
def build_graph(db):  # pylint: disable=unused-argument
    """Build a graph through the service layer, so the graph revision is bumped
    exactly as it is in production."""

    def _build(nodes=(), edges=()):
        for name in nodes:
            NodeService().create(name)
        for source, destination, latency in edges:
            EdgeService().create(source, destination, Decimal(str(latency)))

    return _build


@pytest.fixture
def sample_graph(build_graph):
    """A -> B -> D is the cheapest route (12.5 + 10.9 = 23.4); A -> D direct costs 30."""
    build_graph(
        nodes=["ServerA", "ServerB", "ServerC", "ServerD"],
        edges=[
            ("ServerA", "ServerB", 12.5),
            ("ServerB", "ServerD", 10.9),
            ("ServerA", "ServerD", 30),
            ("ServerB", "ServerC", 10.1),
        ],
    )
