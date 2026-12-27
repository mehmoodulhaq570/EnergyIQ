def test_health(client):
    data = client.get("/api/v1/health").json()
    assert data["status"] == "ok"
    assert data["supabase"] == "not_configured"
    assert data["advisor_provider"] == "fallback"
    assert data["solar_model"] == "baseline-v1"


def test_catalog_endpoints(client):
    locations = client.get("/api/v1/locations").json()
    appliances = client.get("/api/v1/appliances").json()
    discos = client.get("/api/v1/discos").json()

    assert locations[0]["city"] == "Lahore"
    assert locations[0]["disco"] == "LESCO"
    assert len(locations) >= 20
    assert len(appliances) >= 35
    assert {a["key"] for a in appliances} >= {"ac_inverter_1_5_ton", "electric_geyser", "ev_charger"}
    assert {d["code"] for d in discos} == {
        "LESCO",
        "IESCO",
        "FESCO",
        "MEPCO",
        "GEPCO",
        "PESCO",
        "HESCO",
        "SEPCO",
        "QESCO",
        "TESCO",
        "KE",
    }
    # Every city maps to a real company
    codes = {d["code"] for d in discos}
    assert all(loc["disco"] in codes for loc in locations)


def test_resolve_point_snaps_to_nearest_city(client):
    data = client.get("/api/v1/locations/resolve", params={"latitude": 31.6, "longitude": 74.4}).json()
    assert data["nearest_known_city"] == "Lahore"
    assert data["disco"] == "LESCO"
    assert 0 < data["distance_km"] < 20


def test_resolve_rejects_points_outside_pakistan(client):
    response = client.get("/api/v1/locations/resolve", params={"latitude": 51.5, "longitude": -0.1})
    assert response.status_code == 422


def test_unknown_city_is_a_clear_error(client):
    response = client.post("/api/v1/solar/forecast", json={"location_city": "Atlantis", "system_capacity_kw": 5})
    assert response.status_code == 422
    assert "Unknown city" in response.json()["detail"]
