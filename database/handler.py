import threading

from django.conf import settings
from pymongo import MongoClient


class DatabaseHandler:
    """Owns the process-wide MongoDB client.

    ``MongoClient`` is thread-safe and pools connections internally, so one per
    process is correct and one per request would waste sockets. It is created
    lazily, so importing this module (or running ``migrate``) never needs MongoDB.
    """

    def __init__(self):
        self._client = None
        self._lock = threading.Lock()

    @property
    def client(self) -> MongoClient:
        if self._client is None:
            with self._lock:
                if self._client is None:
                    self._client = MongoClient(
                        settings.MONGO_URI,
                        tz_aware=True,
                        serverSelectionTimeoutMS=settings.MONGO_TIMEOUT_MS,
                    )
        return self._client

    @property
    def history_db(self):
        return self.client[settings.MONGO_DB_NAME]

    def ping(self):
        self.client.admin.command("ping")

    def close(self):
        with self._lock:
            if self._client is not None:
                self._client.close()
                self._client = None
