import json

import pytest
from django.core.exceptions import ValidationError as DjangoValidationError

from route_optimizer_service.exceptions import exception_handler, server_error_view
from tests.helpers import error_code

pytestmark = pytest.mark.django_db


def test_unknown_url_uses_the_error_format(api_client):
    res = api_client.get("/does-not-exist")
    assert res.status_code == 404
    assert res.json() == {"error": "Resource not found", "code": "NOT_FOUND"}


def test_method_not_allowed(api_client):
    res = api_client.put("/nodes", {}, format="json")
    assert res.status_code == 405
    assert error_code(res) == "METHOD_NOT_ALLOWED"


def test_malformed_json(api_client):
    res = api_client.post("/nodes", "{not json", content_type="application/json")
    assert res.status_code == 400
    assert error_code(res) == "MALFORMED_REQUEST"


def test_unsupported_media_type(api_client):
    res = api_client.post("/nodes", "name=ServerA", content_type="application/x-www-form-urlencoded")
    assert res.status_code == 415
    assert error_code(res) == "UNSUPPORTED_MEDIA_TYPE"


def test_unexpected_errors_become_a_clean_500():
    res = exception_handler(RuntimeError("boom"), {})
    assert res.status_code == 500
    assert res.data == {"error": "Internal server error", "code": "INTERNAL_ERROR"}


def test_django_validation_errors_are_converted():
    res = exception_handler(DjangoValidationError({"name": ["bad"]}), {})
    assert res.status_code == 400
    assert res.data["code"] == "VALIDATION_ERROR"
    assert res.data["details"] == {"name": ["bad"]}


def test_server_error_view(rf):
    res = server_error_view(rf.get("/"))
    assert res.status_code == 500
    assert json.loads(res.content)["code"] == "INTERNAL_ERROR"
