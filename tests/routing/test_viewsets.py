import pytest
from pymongo.errors import ServerSelectionTimeoutError

from history.repositories import MongoHistoryRepository
from tests.helpers import error_code, post_json

pytestmark = pytest.mark.django_db


def shortest(client, source="ServerA", destination="ServerD", **extra):
    return post_json(client, "/routes/shortest", {"source": source, "destination": destination, **extra})


def test_shortest_route(api_client, sample_graph):
    res = shortest(api_client)
    assert res.status_code == 200
    assert res.json() == {"total_latency": 23.4, "path": ["ServerA", "ServerB", "ServerD"]}


def test_no_path(api_client, sample_graph):
    res = shortest(api_client, "ServerD", "ServerA")  # edges are directed
    assert res.status_code == 404
    assert res.json() == {"error": "No path exists between ServerD and ServerA", "code": "NO_PATH"}


def test_same_source_and_destination(api_client, sample_graph):
    assert shortest(api_client, "ServerA", "ServerA").json() == {"total_latency": 0.0, "path": ["ServerA"]}


def test_unknown_node(api_client, sample_graph):
    res = shortest(api_client, "ServerA", "ServerZ")
    assert res.status_code == 400
    assert error_code(res) == "NODE_NOT_FOUND"


@pytest.mark.parametrize("payload", [{}, {"source": "ServerA"}, {"destination": "ServerD"}])
def test_missing_fields(api_client, sample_graph, payload):
    res = post_json(api_client, "/routes/shortest", payload)
    assert res.status_code == 400
    assert error_code(res) == "VALIDATION_ERROR"


def test_get_is_not_allowed(api_client):
    res = api_client.get("/routes/shortest")
    assert res.status_code == 405
    assert error_code(res) == "METHOD_NOT_ALLOWED"


def test_new_edges_are_reflected_immediately(api_client, sample_graph):
    shortest(api_client)  # warm the cache
    post_json(api_client, "/edges", {"source": "ServerA", "destination": "ServerC", "latency": 1})
    post_json(api_client, "/edges", {"source": "ServerC", "destination": "ServerD", "latency": 1})
    assert shortest(api_client).json() == {"total_latency": 2.0, "path": ["ServerA", "ServerC", "ServerD"]}


def test_deleted_edges_are_reflected_immediately(api_client, sample_graph):
    shortest(api_client)  # warm the cache
    edge = next(
        e for e in api_client.get("/edges").json() if (e["source"], e["destination"]) == ("ServerB", "ServerD")
    )
    api_client.delete(f"/edges/{edge['id']}")
    assert shortest(api_client).json() == {"total_latency": 30.0, "path": ["ServerA", "ServerD"]}


def test_mongo_outage_does_not_break_routing(api_client, sample_graph, monkeypatch):
    def mongo_down(self):
        raise ServerSelectionTimeoutError("mongo down")

    monkeypatch.setattr(MongoHistoryRepository, "_next_id", mongo_down)
    res = shortest(api_client)
    assert res.status_code == 200
    assert res.json()["path"] == ["ServerA", "ServerB", "ServerD"]
