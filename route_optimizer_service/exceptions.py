"""Every error response uses one envelope:

    {"error": "<message>", "code": "DUPLICATE_EDGE", "details": {...}}

``error`` is the human-readable message; ``code`` is stable and machine-readable;
``details`` is only present for validation errors. Domain errors
subclass :class:`APIException` inside their own app (``network/exceptions.py``,
``routing/exceptions.py`` ...) and declare their status there, so moving a code
from 400 to 409/422 is a one-line change on that class.
"""

import logging

from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import JsonResponse
from rest_framework import exceptions as drf
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger(__name__)


class APIException(drf.APIException):
    """Base class for all domain errors raised by the service layer."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "BAD_REQUEST"
    default_detail = "Bad request."

    def __init__(self, detail=None, details=None):
        super().__init__(detail=detail or self.default_detail, code=self.default_code)
        self.details = details


def error_body(code, message, details=None):
    body = {"error": message, "code": code}
    if details:
        body["details"] = details
    return body


# DRF's built-in exceptions -> (code, fixed message or None to use exc.detail)
_DRF_CODES = (
    (drf.ValidationError, "VALIDATION_ERROR", "Request validation failed"),
    (drf.ParseError, "MALFORMED_REQUEST", None),
    (drf.UnsupportedMediaType, "UNSUPPORTED_MEDIA_TYPE", None),
    (drf.NotFound, "NOT_FOUND", None),
    (drf.MethodNotAllowed, "METHOD_NOT_ALLOWED", None),
)


def exception_handler(exc, context):
    # A ValidationError raised by Django (e.g. in a model's clean()) is not handled
    # by DRF and would surface as a 500; convert it to DRF's equivalent first.
    if isinstance(exc, DjangoValidationError):
        exc = drf.ValidationError(detail=getattr(exc, "message_dict", exc.messages))

    if isinstance(exc, APIException):
        return Response(
            error_body(exc.default_code, str(exc.detail), exc.details), status=exc.status_code
        )

    response = drf_exception_handler(exc, context)
    if response is None:  # unexpected error: log it and return a clean 500
        logger.exception("Unhandled error", exc_info=exc)
        return Response(
            error_body("INTERNAL_ERROR", "Internal server error"),
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    code, message = "ERROR", None
    for exc_type, mapped_code, mapped_message in _DRF_CODES:
        if isinstance(exc, exc_type):
            code, message = mapped_code, mapped_message
            break
    details = response.data if isinstance(exc, drf.ValidationError) else None
    response.data = error_body(code, message or str(getattr(exc, "detail", exc)), details)
    return response


def not_found_view(request, exception=None):  # pylint: disable=unused-argument
    return JsonResponse(error_body("NOT_FOUND", "Resource not found"), status=404)


def server_error_view(request):  # pylint: disable=unused-argument
    return JsonResponse(error_body("INTERNAL_ERROR", "Internal server error"), status=500)
