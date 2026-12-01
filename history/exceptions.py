from rest_framework import status

from route_optimizer_service.exceptions import APIException


class HistoryStoreError(Exception):
    """Raised by repositories so callers never depend on a driver's exception types."""


class HistoryUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_code = "HISTORY_UNAVAILABLE"
    default_detail = "Route history is temporarily unavailable."
