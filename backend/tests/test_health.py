from fastapi.testclient import TestClient

from app.main import app


def test_health_check() -> None:
    client = TestClient(app)

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_catalog_endpoints() -> None:
    client = TestClient(app)

    locations = client.get("/api/v1/locations")
    appliances = client.get("/api/v1/appliances")

    assert locations.status_code == 200
    assert appliances.status_code == 200
    assert locations.json()[0]["city"] == "Lahore"
    assert appliances.json()[0]["key"] == "air_conditioner"


def test_energy_profile_preview() -> None:
    client = TestClient(app)

    response = client.post(
        "/api/v1/energy-profiles/preview",
        json={
            "location_city": "Lahore",
            "property_type": "house",
            "input_mode": "appliances",
            "appliances": [
                {
                    "appliance_key": "air_conditioner",
                    "quantity": 2,
                    "hours_per_day": 8,
                    "power_w": 1500,
                }
            ],
        },
    )

    assert response.status_code == 200
    score = response.json()["data_readiness_score"]
    assert 55 <= score <= 100, f"Unexpected readiness score: {score}"


def test_consumption_estimate_from_appliances() -> None:
    client = TestClient(app)

    response = client.post(
        "/api/v1/consumption/estimate",
        json={
            "location_city": "Lahore",
            "property_type": "house",
            "input_mode": "appliances",
            "appliances": [
                {
                    "appliance_key": "air_conditioner",
                    "quantity": 2,
                    "hours_per_day": 8,
                    "power_w": 1500,
                },
                {
                    "appliance_key": "fan",
                    "quantity": 5,
                    "hours_per_day": 10,
                    "power_w": 75,
                },
            ],
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "appliance_estimate"
    assert data["estimated_monthly_kwh"] == 832.5
    assert len(data["appliance_breakdown"]) == 2


def test_consumption_estimate_from_bill() -> None:
    client = TestClient(app)

    response = client.post(
        "/api/v1/consumption/estimate",
        json={
            "location_city": "Karachi",
            "property_type": "apartment",
            "input_mode": "monthly_bill",
            "monthly_bill_pkr": 55000,
            "appliances": [],
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "bill_estimate"
    # Tariff-based reverse calc: Rs. 55,000 bill ≈ 1100-1120 kWh (unprotected 601-700 slab)
    assert 900 < data["estimated_monthly_kwh"] < 1300
    assert data["bill_to_kwh_rate_pkr"] is not None


def test_residential_bill_estimate_uses_above_700_slab() -> None:
    client = TestClient(app)

    response = client.post(
        "/api/v1/bills/estimate",
        json={"monthly_kwh": 877.86, "customer_type": "residential"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["slab_label"] == "Above 700 Units"
    assert data["rate_pkr_per_kwh"] == 47.2
    assert data["estimated_bill_pkr"] > data["subtotal_pkr"]


def test_commercial_bill_estimate() -> None:
    client = TestClient(app)

    response = client.post(
        "/api/v1/bills/estimate",
        json={"monthly_kwh": 500, "customer_type": "small_business"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["customer_type"] == "commercial"
    assert data["rate_pkr_per_kwh"] == 37.44


def test_solar_forecast_for_lahore() -> None:
    client = TestClient(app)

    response = client.post(
        "/api/v1/solar/forecast",
        json={"location_city": "Lahore", "system_capacity_kw": 7},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["location_city"] == "Lahore"
    assert data["system_capacity_kw"] == 7
    assert data["expected_monthly_generation_kwh"] > 800
    assert len(data["monthly_forecast"]) == 12


def test_solar_recommendation_for_lahore_household() -> None:
    client = TestClient(app)

    response = client.post(
        "/api/v1/recommendations/solar",
        json={
            "location_city": "Lahore",
            "monthly_consumption_kwh": 877.86,
            "current_monthly_bill_pkr": 49240,
            "customer_type": "residential",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["recommended_system_kw"] in [3, 4, 5, 6, 7, 8, 9, 10]
    assert data["monthly_savings_pkr"] > 0
    assert len(data["candidates"]) == 8


def test_advisor_fallback_response_is_grounded() -> None:
    client = TestClient(app)

    response = client.post(
        "/api/v1/advisor/chat",
        json={
            "question": "Why do I need this solar size?",
            "context": {
                "location_city": "Lahore",
                "property_type": "house",
                "input_mode": "appliances",
                "monthly_consumption_kwh": 877.86,
                "estimated_bill_pkr": 49240,
                "recommended_solar_kw": 7,
                "expected_solar_generation_kwh": 835.38,
                "bill_after_solar_pkr": 8200,
                "monthly_savings_pkr": 41040,
                "annual_savings_pkr": 492480,
                "payback_years": 2.7,
                "roi_percent": 37.0,
                "co2_avoided_kg_year": 4210,
            },
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["provider"] == "fallback"
    assert "7" in data["answer"]
    assert "monthly_consumption_kwh" in data["grounded_fields"]
