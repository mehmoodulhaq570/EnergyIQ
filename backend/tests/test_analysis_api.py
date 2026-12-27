import pytest
from app.core.auth import CurrentUser, get_optional_user, require_user
from app.main import app
from app.services.repository import InMemoryRepository, get_repository

from tests.conftest import lahore_appliances

ALICE = CurrentUser(id="alice", email="alice@example.com", token="t1")
BOB = CurrentUser(id="bob", email=None, token="t2")


def as_user(user, repo):
    app.dependency_overrides[get_optional_user] = lambda: user
    app.dependency_overrides[require_user] = lambda: user
    app.dependency_overrides[get_repository] = lambda: repo


def test_anonymous_analysis_runs_without_saving(client):
    response = client.post("/api/v1/analysis", json={"profile": lahore_appliances()})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["saved"] is False and data["id"] is None
    assert any("Sign in" in n for n in data["notes"])
    rec = data["recommendation"]
    assert data["solar_forecast"]["system_capacity_kw"] == rec["recommended_system_kw"]
    assert data["advisor_context"]["recommended_solar_kw"] == rec["recommended_system_kw"]
    assert data["advisor_context"]["engine_inputs"]["monthly_profile_kwh"]
    assert data["yearly_bill_pkr"] == pytest.approx(sum(m["bill_before_pkr"] for m in rec["monthly_detail"]), abs=1)
    assert data["title"] == "House in Lahore"
    assert data["readiness"]["score"] >= 70


def test_analysis_uses_solar_preferences(client):
    body = {
        "profile": {
            "location_city": "Karachi",
            "property_type": "apartment",
            "input_mode": "monthly_kwh",
            "monthly_kwh": 300,
        },
        "solar": {"goal": "fastest_payback", "battery_kwh": 5, "metering_mode": "net_metering", "roof_area_m2": 30},
        "title": "My flat",
    }
    data = client.post("/api/v1/analysis", json=body).json()
    assert data["title"] == "My flat"
    assert data["recommendation"]["battery_kwh"] == 5
    assert data["recommendation"]["metering_mode"] == "net_metering"
    assert data["bill"]["disco"] == "KE"


def test_save_list_get_share_delete():
    from fastapi.testclient import TestClient

    client = TestClient(app)
    repo = InMemoryRepository()
    as_user(ALICE, repo)

    created = client.post("/api/v1/analysis", json={"profile": lahore_appliances()}).json()
    assert created["saved"] is True
    analysis_id = created["id"]

    listed = client.get("/api/v1/analyses").json()
    assert [a["id"] for a in listed] == [analysis_id]
    assert listed[0]["shared"] is False
    assert listed[0]["recommended_kw"] == created["recommendation"]["recommended_system_kw"]

    fetched = client.get(f"/api/v1/analyses/{analysis_id}").json()
    assert fetched["recommendation"] == created["recommendation"]

    token = client.post(f"/api/v1/analyses/{analysis_id}/share").json()["share_token"]
    assert client.post(f"/api/v1/analyses/{analysis_id}/share").json()["share_token"] == token  # stable
    app.dependency_overrides.pop(get_optional_user)
    app.dependency_overrides.pop(require_user)
    shared = client.get(f"/api/v1/shared/{token}").json()
    assert shared["id"] is None
    assert shared["recommendation"]["recommended_system_kw"] == created["recommendation"]["recommended_system_kw"]

    # Another user can't see or delete it
    as_user(BOB, repo)
    assert client.get(f"/api/v1/analyses/{analysis_id}").status_code == 404
    assert client.delete(f"/api/v1/analyses/{analysis_id}").status_code == 404
    assert client.get("/api/v1/analyses").json() == []

    as_user(ALICE, repo)
    assert client.delete(f"/api/v1/analyses/{analysis_id}/share").status_code == 204
    assert client.get(f"/api/v1/shared/{token}").status_code == 404
    assert client.delete(f"/api/v1/analyses/{analysis_id}").status_code == 204
    assert client.get(f"/api/v1/analyses/{analysis_id}").status_code == 404


def test_save_failure_does_not_break_the_response(client):
    class Broken(InMemoryRepository):
        def save_analysis(self, user, record):
            raise RuntimeError("db down")

    as_user(ALICE, Broken())
    data = client.post("/api/v1/analysis", json={"profile": lahore_appliances()}).json()
    assert data["saved"] is False
    assert any("could not be saved" in n for n in data["notes"])


def test_history_needs_sign_in(client):
    assert client.get("/api/v1/analyses").status_code == 401
    assert client.get("/api/v1/me").status_code == 401


def test_shared_rejects_short_tokens(client):
    app.dependency_overrides[get_repository] = lambda: InMemoryRepository()
    assert client.get("/api/v1/shared/abc").status_code == 404


def test_saving_unavailable_without_storage(client):
    app.dependency_overrides[require_user] = lambda: ALICE
    app.dependency_overrides[get_repository] = lambda: None
    assert client.get("/api/v1/analyses").status_code == 503
