from app.core.config import get_settings
from app.core.middleware import limiter


def test_security_headers(client):
    response = client.get("/api/v1/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"


def test_rate_limit(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "rate_limit_per_minute", 3)
    limiter.hits.clear()
    codes = [client.get("/api/v1/locations").status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]


def test_advisor_has_its_own_limit(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "advisor_rate_limit_per_minute", 1)
    limiter.hits.clear()
    from tests.test_advisor import CONTEXT

    body = {"question": "Why this size?", "context": CONTEXT}
    assert client.post("/api/v1/advisor/chat", json=body).status_code == 200
    assert client.post("/api/v1/advisor/chat", json=body).status_code == 429
    assert client.get("/api/v1/locations").status_code == 200


def test_request_size_limit(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "max_request_bytes", 100)
    response = client.post("/api/v1/bills/estimate", content=b"x" * 500, headers={"Content-Type": "application/json"})
    assert response.status_code == 413


def test_unhandled_errors_hide_details(monkeypatch):
    from app.api import catalog
    from app.main import app
    from fastapi.testclient import TestClient

    def boom():
        raise RuntimeError("secret internals")

    monkeypatch.setattr(catalog, "get_locations", boom)
    response = TestClient(app, raise_server_exceptions=False).get("/api/v1/locations")
    assert response.status_code == 500
    assert "secret" not in response.text
