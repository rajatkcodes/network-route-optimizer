import pytest

from history.repositories import MongoHistoryRepository
from route_optimizer_service.middleware.healthcheck import HealthCheckMiddleware

pytestmark = pytest.mark.django_db


def test_liveness(api_client):
    res = api_client.get("/health/live")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_readiness_checks_both_stores(api_client):
    res = api_client.get("/health/ready")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "mysql": "ok", "history": "ok"}


def test_readiness_reports_history_down(api_client, monkeypatch):
    def down(self):
        raise RuntimeError("mongo down")

    monkeypatch.setattr(MongoHistoryRepository, "ping", down)
    res = api_client.get("/health/ready")
    assert res.status_code == 503
    assert res.json() == {"status": "degraded", "mysql": "ok", "history": "down"}


def test_readiness_reports_mysql_down(api_client, monkeypatch):
    def down():
        raise RuntimeError("mysql down")

    monkeypatch.setattr(HealthCheckMiddleware, "_ping_mysql", staticmethod(down))
    res = api_client.get("/health/ready")
    assert res.status_code == 503
    assert res.json()["mysql"] == "down"


def test_probes_are_not_request_logged(api_client):
    assert "X-Request-ID" not in api_client.get("/health/live")


def test_request_id_is_echoed(api_client):
    assert api_client.get("/nodes", HTTP_X_REQUEST_ID="abc-123")["X-Request-ID"] == "abc-123"


@pytest.mark.parametrize("incoming", [None, "bad id with spaces", "x" * 200])
def test_request_id_is_generated_when_absent_or_unsafe(api_client, incoming):
    headers = {"HTTP_X_REQUEST_ID": incoming} if incoming else {}
    request_id = api_client.get("/nodes", **headers)["X-Request-ID"]
    assert len(request_id) == 32 and request_id != incoming


def test_errors_are_logged_at_warning(api_client, caplog):
    api_client.delete("/nodes/999")
    assert any(r.levelname == "WARNING" and "status=404" in r.getMessage() for r in caplog.records)
