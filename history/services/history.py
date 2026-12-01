import logging

from history.exceptions import HistoryStoreError, HistoryUnavailable
from history.repositories import MongoHistoryRepository

logger = logging.getLogger(__name__)


class HistoryService:
    def __init__(self, repository: MongoHistoryRepository | None = None):
        self.repository = repository or MongoHistoryRepository()

    def record(self, source: str, destination: str, route) -> None:
        """Best-effort: a history outage must never take routing down with it."""
        total, path = (route.total_latency, route.path) if route else (None, [])
        try:
            self.repository.record(source, destination, total, path)
        except HistoryStoreError:
            logger.exception("Failed to record route history for %s -> %s", source, destination)

    def query(self, **filters) -> list[dict]:
        try:
            return self.repository.query(**filters)
        except HistoryStoreError as exc:
            logger.exception("Failed to read route history")
            raise HistoryUnavailable() from exc
