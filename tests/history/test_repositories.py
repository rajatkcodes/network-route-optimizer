"""MongoHistoryRepository against the real MongoDB from docker compose."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from pymongo.errors import ServerSelectionTimeoutError

from history.exceptions import HistoryStoreError
from history.repositories import MongoHistoryRepository


def day(n):
    return datetime(2026, 1, n, tzinfo=UTC)


@pytest.fixture
def repo(mongo_db):
    return MongoHistoryRepository(mongo_db)


def test_defaults_to_the_shared_handler_database(mongo_db):
    assert MongoHistoryRepository().database.name == mongo_db.name


def test_record_round_trip(repo):
    entry = repo.record("ServerA", "ServerB", Decimal("1.5"), ("ServerA", "ServerB"), created_at=day(1))
    assert entry == {
        "id": 1,
        "source": "ServerA",
        "destination": "ServerB",
        "total_latency": 1.5,
        "path": ["ServerA", "ServerB"],
        "created_at": day(1),
    }
    assert repo.query() == [entry]


def test_query_filters_and_paging(repo):
    repo.record("A", "B", 1.5, ["A", "B"], created_at=day(1))
    repo.record("A", "C", None, [], created_at=day(2))
    repo.record("B", "C", 2, ["B", "C"], created_at=day(3))

    assert [e["id"] for e in repo.query()] == [3, 2, 1]  # newest first
    assert [e["id"] for e in repo.query(source=" a ")] == [2, 1]  # case-insensitive
    assert [e["id"] for e in repo.query(destination="C")] == [3, 2]
    assert [e["id"] for e in repo.query(source="A", destination="c")] == [2]
    assert [e["id"] for e in repo.query(date_from=day(2))] == [3, 2]
    assert [e["id"] for e in repo.query(date_to=day(2))] == [2, 1]
    assert [e["id"] for e in repo.query(limit=1, offset=1)] == [2]


def test_indexes_are_created(repo):
    repo.record("A", "B", 1, ["A", "B"])
    keys = [tuple(index["key"]) for index in repo.collection.list_indexes()]
    assert ("source_key", "destination_key", "created_at") in keys


def test_ids_stay_unique_under_concurrency(repo):
    with ThreadPoolExecutor(8) as pool:
        entries = list(pool.map(lambda i: repo.record("A", "B", i + 1, ["A", "B"]), range(50)))
    assert sorted(e["id"] for e in entries) == list(range(1, 51))


def test_driver_errors_are_wrapped(repo, monkeypatch):
    def down(*args, **kwargs):
        raise ServerSelectionTimeoutError("down")

    monkeypatch.setattr(repo.collection, "insert_one", down)
    monkeypatch.setattr(repo.collection, "find", down)
    with pytest.raises(HistoryStoreError):
        repo.record("A", "B", 1, ["A", "B"])
    with pytest.raises(HistoryStoreError):
        repo.query()


def test_ping(repo):
    repo.ping()
