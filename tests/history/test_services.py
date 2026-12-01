from decimal import Decimal

import pytest

from history.exceptions import HistoryStoreError, HistoryUnavailable
from history.services import HistoryService
from routing.algorithms import Route


class InMemoryRepository:
    def __init__(self, fail=False):
        self.fail = fail
        self.entries = []

    def record(self, source, destination, total_latency, path, created_at=None):
        if self.fail:
            raise HistoryStoreError("down")
        self.entries.append((source, destination, total_latency, list(path)))
        return {}

    def query(self, **filters):
        if self.fail:
            raise HistoryStoreError("down")
        return [{"filters": filters}]

    def ping(self):
        return None


def test_records_a_route():
    repo = InMemoryRepository()
    HistoryService(repo).record("A", "B", Route(Decimal("1.5"), ("A", "B")))
    assert repo.entries == [("A", "B", Decimal("1.5"), ["A", "B"])]


def test_records_a_missing_route_as_null():
    repo = InMemoryRepository()
    HistoryService(repo).record("A", "B", None)
    assert repo.entries == [("A", "B", None, [])]


def test_record_is_best_effort(caplog):
    HistoryService(InMemoryRepository(fail=True)).record("A", "B", None)
    assert "Failed to record route history for A -> B" in caplog.text


def test_query_passes_filters_through():
    assert HistoryService(InMemoryRepository()).query(source="A", limit=5) == [{"filters": {"source": "A", "limit": 5}}]


def test_query_failure_is_a_503():
    with pytest.raises(HistoryUnavailable):
        HistoryService(InMemoryRepository(fail=True)).query()
