import logging

from django.db import connection
from django.http import JsonResponse

from history.repositories import MongoHistoryRepository

logger = logging.getLogger(__name__)


class HealthCheckMiddleware:
    """Answers liveness/readiness probes before the rest of the stack runs.

    * ``/health/live``  - the process is up (used by the container HEALTHCHECK).
    * ``/health/ready`` - both stores answer (used by the ALB / ECS target group),
      reported per store so an outage is easy to pin down.
    """

    LIVENESS_PATH = "/health/live"
    READINESS_PATH = "/health/ready"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == "GET":
            if request.path == self.LIVENESS_PATH:
                return self.liveness()
            if request.path == self.READINESS_PATH:
                return self.readiness()
        return self.get_response(request)

    @staticmethod
    def liveness():
        return JsonResponse({"status": "ok"})

    @classmethod
    def readiness(cls):
        checks = {
            "mysql": cls._check(cls._ping_mysql),
            "history": cls._check(MongoHistoryRepository().ping),
        }
        healthy = all(value == "ok" for value in checks.values())
        return JsonResponse(
            {"status": "ok" if healthy else "degraded", **checks},
            status=200 if healthy else 503,
        )

    @staticmethod
    def _ping_mysql():
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")

    @staticmethod
    def _check(probe):
        try:
            probe()
            return "ok"
        except Exception:  # pylint: disable=broad-except  # any failure means "not ready"
            logger.exception("Readiness check failed")
            return "down"
