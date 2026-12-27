import pytest
from app.schemas.solar import PanelSetup
from app.services.solar import optimal_tilt, orientation_factor, solar_hourly_shape


def forecast(client, **body):
    response = client.post("/api/v1/solar/forecast", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def test_lahore_7kw_baseline(client):
    data = forecast(client, location_city="Lahore", system_capacity_kw=7)
    assert data["method"] == "baseline"
    assert len(data["monthly_forecast"]) == 12
    assert 750 < data["expected_monthly_generation_kwh"] < 950
    assert data["annual_p10_kwh"] < data["expected_annual_generation_kwh"] < data["annual_p90_kwh"]
    may = next(m for m in data["monthly_forecast"] if m["month"] == "May")
    dec = next(m for m in data["monthly_forecast"] if m["month"] == "Dec")
    assert may["generation_kwh"] > dec["generation_kwh"]


def test_generation_scales_with_size(client):
    a = forecast(client, location_city="Multan", system_capacity_kw=5)
    b = forecast(client, location_city="Multan", system_capacity_kw=10)
    assert b["expected_annual_generation_kwh"] == pytest.approx(2 * a["expected_annual_generation_kwh"], rel=1e-3)


def test_shading_and_degradation(client):
    base = forecast(client, location_city="Lahore", system_capacity_kw=5)
    shaded = forecast(client, location_city="Lahore", system_capacity_kw=5, shading_percent=20)
    old = forecast(client, location_city="Lahore", system_capacity_kw=5, year=11)
    assert shaded["expected_annual_generation_kwh"] == pytest.approx(
        base["expected_annual_generation_kwh"] * 0.8, rel=1e-3
    )
    assert old["expected_annual_generation_kwh"] == pytest.approx(
        base["expected_annual_generation_kwh"] * 0.995**10, rel=1e-3
    )


def test_orientation():
    assert optimal_tilt(31.5) == pytest.approx(28.4, abs=0.1)
    assert orientation_factor(31.5, PanelSetup()) == 1
    flat = orientation_factor(31.5, PanelSetup(tilt_deg=0))
    east = orientation_factor(31.5, PanelSetup(tilt_deg=30, azimuth_deg=90))
    assert 0.85 < flat < 0.95
    assert 0.8 < east < 0.9


def test_any_point_in_pakistan(client):
    data = forecast(client, latitude=29.0, longitude=70.0, system_capacity_kw=5)
    assert data["location"]["distance_km"] > 0
    assert data["peak_sun_hours"] > 4.5
    assert any("nearest" in n for n in data["notes"])


def test_hourly_shape():
    june = solar_hourly_shape(31.5, 5)
    december = solar_hourly_shape(31.5, 11)
    assert sum(june) == pytest.approx(1)
    assert june[3] == 0 and june[22] == 0
    assert sum(1 for v in june if v > 0) > sum(1 for v in december if v > 0)  # longer days in summer
    assert max(range(24), key=lambda h: june[h]) in (11, 12)
