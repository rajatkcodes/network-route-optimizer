import threading

from django.utils import timezone
from pymongo import ASCENDING, DESCENDING, ReturnDocument
from pymongo.errors import PyMongoError

from database import db_handler
from history.exceptions import HistoryStoreError


class MongoHistoryRepository:
    COLLECTION = "route_queries"
    COUNTERS = "counters"

    _indexed: set[str] = set()  # databases whose indexes this process has ensured
    _index_lock = threading.Lock()

    def __init__(self, database=None):
        self.database = database if database is not None else db_handler.history_db
        self.collection = self.database[self.COLLECTION]
        self.counters = self.database[self.COUNTERS]

    def ensure_indexes(self):
        """Idempotent; runs once per database per process."""
        if self.database.name in self._indexed:
            return
        with self._index_lock:
            if self.database.name in self._indexed:
                return
            self.collection.create_index([("created_at", DESCENDING)])
            self.collection.create_index(
                [("source_key", ASCENDING), ("destination_key", ASCENDING), ("created_at", DESCENDING)]
            )
            self._indexed.add(self.database.name)

    def record(self, source, destination, total_latency, path, created_at=None):
        try:
            self.ensure_indexes()
            doc = {
                "_id": self._next_id(),
                "source": source,
                "destination": destination,
                "source_key": source.casefold(),
                "destination_key": destination.casefold(),
                "total_latency": None if total_latency is None else float(total_latency),
                "path": list(path),
                "created_at": created_at or timezone.now(),
            }
            self.collection.insert_one(doc)
        except PyMongoError as exc:
            raise HistoryStoreError(str(exc)) from exc
        return self._to_entry(doc)

    def query(  # pylint: disable=too-many-arguments
        self, source=None, destination=None, date_from=None, date_to=None, limit=50, offset=0
    ):
        criteria = {}
        if source:
            criteria["source_key"] = source.strip().casefold()
        if destination:
            criteria["destination_key"] = destination.strip().casefold()
        if date_from or date_to:
            criteria["created_at"] = {}
            if date_from:
                criteria["created_at"]["$gte"] = date_from
            if date_to:
                criteria["created_at"]["$lte"] = date_to

        try:
            cursor = (
                self.collection.find(criteria)
                .sort([("created_at", DESCENDING), ("_id", DESCENDING)])
                .skip(offset)
                .limit(limit)
            )
            return [self._to_entry(doc) for doc in cursor]
        except PyMongoError as exc:
            raise HistoryStoreError(str(exc)) from exc

    def ping(self):
        self.database.client.admin.command("ping")

    def _next_id(self) -> int:
        # Atomic counter gives the human-friendly sequential ids the API exposes.
        doc = self.counters.find_one_and_update(
            {"_id": self.COLLECTION},
            {"$inc": {"seq": 1}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        return doc["seq"]

    @staticmethod
    def _to_entry(doc) -> dict:
        return {
            "id": doc["_id"],
            "source": doc["source"],
            "destination": doc["destination"],
            "total_latency": doc["total_latency"],
            "path": doc["path"],
            "created_at": doc["created_at"],
        }
