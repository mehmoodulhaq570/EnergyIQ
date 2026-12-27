import pytest


def recommend(client, **body):
    body.setdefault("location_city", "Lahore")
    response = client.post("/api/v1/recommendations/solar", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def test_lahore_household(client):
    data = recommend(client, monthly_consumption_kwh=877.86, current_monthly_bill_pkr=49240)
    assert 3 <= data["recommended_system_kw"] <= 15
    assert data["monthly_savings_pkr"] > 0
    assert data["payback_years"] and 1 < data["payback_years"] < 10
    assert data["npv_pkr"] > 0 and data["irr_percent"] > 10
    assert len(data["candidates"]) >= 5
    assert len(data["monthly_detail"]) == 12
    assert len(data["cash_flow"]) == 26
    assert data["cash_flow"][-1]["cumulative_pkr"] == pytest.approx(data["lifetime_savings_pkr"], abs=2)
    assert data["reasons"] and str(data["recommended_system_kw"]).rstrip("0").rstrip(".") in data["reasons"][0]
    assert {b["battery_kwh"] for b in data["battery_options"]} == {0, 5, 10, 15}
    assert data["cost_breakdown"]["total_pkr"] == data["system_cost_pkr"]
    assert data["panel_count"] >= data["recommended_system_kw"] * 1000 / 580


def test_energy_balance_per_month(client):
    data = recommend(client, monthly_consumption_kwh=600)
    for m in data["monthly_detail"]:
        assert m["self_consumed_kwh"] + m["imported_kwh"] == pytest.approx(m["load_kwh"], abs=0.5)
        assert m["self_consumed_kwh"] + m["exported_kwh"] <= m["generation_kwh"] + 0.5


def test_goals_rank_differently(client):
    savings = recommend(client, monthly_consumption_kwh=877.86, goal="max_savings")
    payback = recommend(client, monthly_consumption_kwh=877.86, goal="fastest_payback")
    assert payback["recommended_system_kw"] <= savings["recommended_system_kw"]
    assert payback["payback_years"] <= savings["payback_years"]


def test_roof_and_sanctioned_load_limits(client):
    roof = recommend(client, monthly_consumption_kwh=1500, roof_area_m2=20)
    assert roof["recommended_system_kw"] <= 3
    assert any("roof" in n for n in roof["notes"])
    sanctioned = recommend(client, monthly_consumption_kwh=1500, sanctioned_load_kw=5)
    assert max(c["system_capacity_kw"] for c in sanctioned["candidates"]) <= 5


def test_protected_user_keeps_protected_status(client):
    data = recommend(client, location_city="Multan", monthly_consumption_kwh=150)
    for m in data["monthly_detail"]:
        assert m["bill_after_pkr"] <= m["bill_before_pkr"] + 1
    assert data["monthly_savings_pkr"] >= 0


def test_metering_modes(client):
    net_billing = recommend(client, monthly_consumption_kwh=500, min_system_kw=6, max_system_kw=6)
    none = recommend(client, monthly_consumption_kwh=500, min_system_kw=6, max_system_kw=6, metering_mode="none")
    net_metering = recommend(
        client, monthly_consumption_kwh=500, min_system_kw=6, max_system_kw=6, metering_mode="net_metering"
    )
    assert none["annual_savings_pkr"] < net_billing["annual_savings_pkr"] <= net_metering["annual_savings_pkr"]


def test_battery_adds_backup_and_cost(client):
    plain = recommend(client, monthly_consumption_kwh=700, min_system_kw=6, max_system_kw=6)
    battery = recommend(client, monthly_consumption_kwh=700, min_system_kw=6, max_system_kw=6, battery_kwh=10)
    assert battery["system_cost_pkr"] > plain["system_cost_pkr"]
    assert battery["self_sufficiency"] > plain["self_sufficiency"]
    assert battery["backup_hours"] > 0 and plain["backup_hours"] == 0
    assert battery["cost_breakdown"]["inverter_pkr"] > plain["cost_breakdown"]["inverter_pkr"]  # hybrid


def test_financing(client):
    data = recommend(
        client,
        monthly_consumption_kwh=800,
        financing={"down_payment_percent": 20, "markup_percent": 18, "tenure_years": 5},
    )
    loan = data["loan"]
    assert loan["principal_pkr"] == pytest.approx(data["system_cost_pkr"] * 0.8, abs=1)
    assert loan["monthly_installment_pkr"] > loan["principal_pkr"] / 60
    assert loan["monthly_net_pkr"] == pytest.approx(
        loan["average_monthly_savings_pkr"] - loan["monthly_installment_pkr"], abs=1
    )


def test_turnkey_price_override(client):
    data = recommend(
        client, monthly_consumption_kwh=600, min_system_kw=5, max_system_kw=5, cost_per_kw_pkr=150000, fixed_costs_pkr=0
    )
    assert data["system_cost_pkr"] == pytest.approx(750000, abs=1)


def test_business_profile(client):
    data = recommend(client, location_city="Islamabad", monthly_consumption_kwh=500, property_type="small_business")
    assert data["self_sufficiency"] > 0.4  # daytime load matches solar


def test_rejects_bad_profile(client):
    response = client.post(
        "/api/v1/recommendations/solar",
        json={"location_city": "Lahore", "monthly_consumption_kwh": 500, "monthly_profile_kwh": [1, 2, 3]},
    )
    assert response.status_code == 422
