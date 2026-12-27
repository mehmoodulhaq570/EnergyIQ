import pytest

from tests.conftest import lahore_appliances

COOLING_COMPOSITE = [0, 0, 0.1, 0.45, 0.85, 1, 1, 1, 0.8, 0.35, 0, 0]
DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def estimate(client, body):
    response = client.post("/api/v1/consumption/estimate", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def test_appliance_duty_cycle_and_seasons(client):
    body = {
        "location_city": "Lahore",
        "property_type": "house",
        "input_mode": "appliances",
        "appliances": [{"appliance_key": "air_conditioner", "quantity": 2, "hours_per_day": 8, "power_w": 1500}],
    }
    data = estimate(client, body)
    daily = 2 * 1500 * 8 * 0.85 / 1000  # duty cycle 0.85 for a non-inverter AC
    expected = [daily * d * f for d, f in zip(DAYS, COOLING_COMPOSITE)]
    got = [m["kwh"] for m in data["monthly_profile"]]
    assert got == pytest.approx(expected, abs=0.01)
    assert data["peak_month_kwh"] == pytest.approx(632.4, abs=0.01)
    assert data["low_month_kwh"] == 0
    assert data["estimated_monthly_kwh"] == pytest.approx(sum(expected) / 12, abs=0.01)


def test_summer_peak_winter_low_for_lahore_house(client):
    data = estimate(client, lahore_appliances())
    by_month = {m["month"]: m["kwh"] for m in data["monthly_profile"]}
    assert by_month["Jul"] > 2 * by_month["Jan"]
    assert data["peak_month"] in {"Jun", "Jul", "Aug"}
    assert data["appliance_breakdown"][0]["appliance_key"] == "air_conditioner"
    assert sum(a["share_percent"] for a in data["appliance_breakdown"]) == pytest.approx(100, abs=0.5)
    assert 0.3 < data["daytime_share"] < 0.6
    assert data["confidence"] == "high"


def test_quetta_uses_less_cooling_than_multan(client):
    def annual(city):
        return estimate(client, {**lahore_appliances(), "location_city": city})["annual_kwh"]

    assert annual("Quetta") < annual("Multan")


def test_monthly_kwh_is_the_average_month(client):
    data = estimate(
        client, {"location_city": "Lahore", "property_type": "house", "input_mode": "monthly_kwh", "monthly_kwh": 600}
    )
    assert data["estimated_monthly_kwh"] == pytest.approx(600, abs=0.1)
    assert data["peak_month_kwh"] > 600 > data["low_month_kwh"]


def test_reference_month_pins_that_month(client):
    data = estimate(
        client,
        {
            "location_city": "Lahore",
            "property_type": "house",
            "input_mode": "monthly_kwh",
            "monthly_kwh": 900,
            "reference_month": 7,
        },
    )
    july = data["monthly_profile"][6]
    assert july["kwh"] == pytest.approx(900, abs=0.1)
    assert july["source"] == "reading"
    assert data["estimated_monthly_kwh"] < 900


def test_bill_input_reverse_calculated(client):
    data = estimate(
        client,
        {
            "location_city": "Karachi",
            "property_type": "apartment",
            "input_mode": "monthly_bill",
            "monthly_bill_pkr": 55000,
        },
    )
    assert data["source"] == "bill_estimate"
    assert 800 < data["estimated_monthly_kwh"] < 1100
    assert data["bill_to_kwh_rate_pkr"] > 47


def test_history_fills_missing_months(client):
    history = [{"month": 1, "kwh": 300}, {"month": 4, "kwh": 450}, {"month": 7, "kwh": 900}, {"month": 10, "kwh": 500}]
    data = estimate(
        client,
        {"location_city": "Lahore", "property_type": "house", "input_mode": "history", "history": history},
    )
    months = data["monthly_profile"]
    assert months[0]["kwh"] == 300 and months[0]["source"] == "reading"
    assert months[6]["kwh"] == 900
    assert months[5]["source"] == "estimate"
    assert months[5]["kwh"] > months[1]["kwh"]  # June estimated above February
    assert data["source"] == "history"


def test_history_accepts_bills(client):
    data = estimate(
        client,
        {
            "location_city": "Lahore",
            "property_type": "house",
            "input_mode": "history",
            "history": [{"month": 6, "bill_pkr": 40000}, {"month": 12, "bill_pkr": 12000}],
        },
    )
    assert data["monthly_profile"][5]["kwh"] > data["monthly_profile"][11]["kwh"]


@pytest.mark.parametrize(
    "body",
    [
        {"property_type": "house", "input_mode": "monthly_kwh", "monthly_kwh": 300},  # no location
        {"location_city": "Lahore", "property_type": "house", "input_mode": "monthly_bill"},
        {"location_city": "Lahore", "property_type": "house", "input_mode": "appliances", "appliances": []},
        {
            "location_city": "Lahore",
            "property_type": "house",
            "input_mode": "history",
            "history": [{"month": 1, "kwh": 1}, {"month": 1, "kwh": 2}],
        },
    ],
)
def test_invalid_inputs(client, body):
    assert client.post("/api/v1/consumption/estimate", json=body).status_code == 422


def test_unknown_appliance_is_skipped(client):
    body = lahore_appliances()
    body["appliances"].append({"appliance_key": "flux_capacitor", "quantity": 1, "hours_per_day": 1})
    data = estimate(client, body)
    assert any("flux_capacitor" in n for n in data["notes"])


def test_readiness_scores(client):
    def score(body):
        return client.post("/api/v1/energy-profiles/preview", json=body).json()

    kwh = score({"location_city": "Lahore", "property_type": "house", "input_mode": "monthly_kwh", "monthly_kwh": 500})
    assert kwh["data_readiness_score"] == 85
    assert "positive_value" not in kwh["factors"]

    defaults = score(
        {
            "location_city": "Lahore",
            "property_type": "house",
            "input_mode": "appliances",
            "appliances": [
                {"appliance_key": k, "quantity": 1, "hours_per_day": h}
                for k, h in [("fan", 12), ("television", 5), ("laptop", 6)]
            ],
        }
    )
    assert "detailed_usage" not in defaults["factors"]  # hours are the catalog defaults

    detailed = score(
        {
            "location_city": "Lahore",
            "property_type": "house",
            "input_mode": "appliances",
            "appliances": [
                {"appliance_key": k, "quantity": 1, "hours_per_day": h}
                for k, h in [("fan", 10), ("television", 3), ("laptop", 9)]
            ],
        }
    )
    assert "detailed_usage" in detailed["factors"]

    history = score(
        {
            "location_city": "Lahore",
            "property_type": "house",
            "input_mode": "history",
            "history": [{"month": m, "kwh": 400} for m in range(1, 13)],
        }
    )
    assert history["data_readiness_score"] == 100
