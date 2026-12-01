from datetime import UTC, datetime

import pytest

from history.repositories import MongoHistoryRepository
from tests.helpers import error_code, post_json

pytestmark = pytest.mark.django_db


def shortest(client, source, destination):
    return post_json(client, "/routes/shortest", {"source": source, "destination": destination})


def test_successful_query_is_recorded(api_client, sample_graph):
    shortest(api_client, "ServerA", "ServerD")
    res = api_client.get("/routes/history")
    assert res.status_code == 200
    [entry] = res.json()
    assert entry["id"] == 1
    assert (entry["source"], entry["destination"]) == ("ServerA", "ServerD")
    assert entry["total_latency"] == 23.4
    assert entry["path"] == ["ServerA", "ServerB", "ServerD"]
    assert entry["created_at"].endswith("Z")


def test_no_path_query_is_recorded_with_null_latency(api_client, sample_graph):
    shortest(api_client, "ServerD", "ServerA")
    [entry] = api_client.get("/routes/history").json()
    assert entry["total_latency"] is None
    assert entry["path"] == []


def test_invalid_query_is_not_recorded(api_client, sample_graph):
    shortest(api_client, "ServerA", "ServerZ")
    assert api_client.get("/routes/history").json() == []


def test_newest_first_with_sequential_ids(api_client, sample_graph):
    shortest(api_client, "ServerA", "ServerD")
    shortest(api_client, "ServerB", "ServerC")
    assert [e["id"] for e in api_client.get("/routes/history").json()] == [2, 1]


def test_filter_by_source_and_destination(api_client, sample_graph):
    shortest(api_client, "ServerA", "ServerD")
    shortest(api_client, "ServerB", "ServerC")
    shortest(api_client, "ServerA", "ServerC")

    by_source = api_client.get("/routes/history", {"source": "ServerA"}).json()
    assert {e["destination"] for e in by_source} == {"ServerD", "ServerC"}
    both = api_client.get("/routes/history", {"source": "servera", "destination": "ServerC"}).json()
    assert len(both) == 1


def test_limit_and_offset(api_client, sample_graph):
    for _ in range(5):
        shortest(api_client, "ServerA", "ServerD")
    assert [e["id"] for e in api_client.get("/routes/history", {"limit": 2}).json()] == [5, 4]
    assert [e["id"] for e in api_client.get("/routes/history", {"limit": 2, "offset": 2}).json()] == [3, 2]


def test_date_range(api_client):
    repo = MongoHistoryRepository()
    for day in (1, 2, 3):
        repo.record("A", "B", 1, ["A", "B"], created_at=datetime(2026, 2, day, 12, tzinfo=UTC))

    res = api_client.get(
        "/routes/history", {"date_from": "2026-02-02T00:00:00Z", "date_to": "2026-02-02T23:59:59Z"}
    )
    assert [e["created_at"] for e in res.json()] == ["2026-02-02T12:00:00Z"]


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 501},
        {"limit": "ten"},
        {"offset": -1},
        {"date_from": "yesterday"},
        {"date_from": "2026-02-03T00:00:00Z", "date_to": "2026-02-01T00:00:00Z"},
    ],
)
def test_invalid_query_params(api_client, params):
    res = api_client.get("/routes/history", params)
    assert res.status_code == 400
    assert error_code(res) == "VALIDATION_ERROR"


def test_store_outage_is_a_503(api_client, monkeypatch):
    from history.exceptions import HistoryStoreError  # pylint: disable=import-outside-toplevel

    def down(self, **filters):
        raise HistoryStoreError("down")

    monkeypatch.setattr(MongoHistoryRepository, "query", down)
    res = api_client.get("/routes/history")
    assert res.status_code == 503
    assert error_code(res) == "HISTORY_UNAVAILABLE"
