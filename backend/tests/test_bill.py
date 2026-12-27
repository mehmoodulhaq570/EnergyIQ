import pytest
from app.schemas.bill import BillOptions
from app.services.bill import bill_total, compute_bill, kwh_from_bill

RES = BillOptions(customer_type="residential", disco="IESCO")


def post(client, **body):
    response = client.post("/api/v1/bills/estimate", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def test_above_700_hand_calculated(client):
    # 878 units -> Above 700: 47.20/kWh + Rs 675 fixed
    data = post(client, monthly_kwh=877.86, customer_type="residential", disco="IESCO")
    assert data["slab_label"] == "Above 700 Units"
    assert data["rate_pkr_per_kwh"] == 47.2
    items = {i["key"]: i["amount_pkr"] for i in data["line_items"]}
    assert items["energy"] == pytest.approx(41434.99, abs=0.01)
    assert items["fixed"] == 675
    assert items["duty"] == pytest.approx(621.52, abs=0.01)  # 1.5% of energy
    assert items["gst"] == pytest.approx(7579.80, abs=0.01)  # 18% of energy + fixed
    assert items["tv_fee"] == 35 and items["meter_rent"] == 25
    assert data["estimated_bill_pkr"] == pytest.approx(50371.31, abs=0.02)
    assert data["subtotal_pkr"] == pytest.approx(42109.99, abs=0.01)
    assert data["forecast_plus_10_percent_pkr"] > data["estimated_bill_pkr"]


def test_protected_vs_unprotected_150_units(client):
    protected = post(client, monthly_kwh=150, disco="IESCO")
    unprotected = post(client, monthly_kwh=150, disco="IESCO", is_protected=False)
    assert protected["category"] == "protected"
    assert protected["estimated_bill_pkr"] == pytest.approx(2746.04, abs=0.02)
    assert unprotected["category"] == "unprotected"
    assert unprotected["estimated_bill_pkr"] == pytest.approx(5596.12, abs=0.02)


@pytest.mark.parametrize(
    ("units", "label"),
    [
        (100, "1-100 Units"),
        (101, "101-200 Units"),
        (200, "101-200 Units"),
        (201, "201-300 Units"),
        (700, "601-700 Units"),
        (701, "Above 700 Units"),
    ],
)
def test_unprotected_slab_edges(units, label):
    result = compute_bill(units, RES.model_copy(update={"is_protected": False}))
    assert result.slab["label"] == label


def test_protected_flag_above_200_falls_back_to_unprotected():
    assert compute_bill(250, RES.model_copy(update={"is_protected": True})).category == "unprotected"


def test_lifeline():
    result = compute_bill(80, RES.model_copy(update={"is_lifeline": True}))
    assert result.category == "protected_lifeline"
    assert result.slab["rate_pkr_per_kwh"] == 7.74


def test_commercial(client):
    data = post(client, monthly_kwh=500, customer_type="small_business", disco="IESCO")
    assert data["customer_type"] == "commercial"
    assert data["rate_pkr_per_kwh"] == 37.44
    assert data["estimated_bill_pkr"] == pytest.approx(23610.40, abs=0.02)


def test_k_electric_and_city_lookup(client):
    by_city = post(client, monthly_kwh=300, location_city="Karachi")
    assert by_city["disco"] == "KE"
    assert by_city["disco_name"] == "K-Electric"


def test_non_filer_income_tax_above_threshold():
    filer = compute_bill(900, RES)
    non_filer = compute_bill(900, RES.model_copy(update={"is_tax_filer": False}))
    assert filer.amount("income_tax") == 0
    assert non_filer.amount("income_tax") == pytest.approx(filer.total * 0.075, abs=0.05)


def test_three_phase_meter_rent():
    single = compute_bill(300, RES)
    three = compute_bill(300, RES.model_copy(update={"connection_phase": "three"}))
    assert three.total - single.total == pytest.approx(50)


def test_without_taxes_is_base_tariff_only():
    result = compute_bill(300, RES.model_copy(update={"include_taxes": False}))
    assert {i.key for i in result.line_items} == {"energy", "fixed"}


def test_slab_warning_near_edge(client):
    data = post(client, monthly_kwh=195, disco="IESCO")
    assert data["slab_warning"]["units_to_next_slab"] == 6
    assert data["slab_warning"]["extra_cost_pkr"] > 2000  # protected -> unprotected jump


@pytest.mark.parametrize("kwh", [37, 99, 150, 201, 350, 650, 878, 1500, 3000])
@pytest.mark.parametrize("protected", [None, False])
def test_reverse_round_trip_within_one_percent(kwh, protected):
    options = RES.model_copy(update={"is_protected": protected})
    bill = bill_total(kwh, options)
    back, exact = kwh_from_bill(bill, options)
    assert exact
    assert back == pytest.approx(kwh, rel=0.01)


def test_reverse_commercial_round_trip():
    options = BillOptions(customer_type="commercial", disco="LESCO")
    back, _ = kwh_from_bill(bill_total(640, options), options)
    assert back == pytest.approx(640, rel=0.01)


def test_reverse_amount_in_slab_gap_is_flagged(client):
    # Between 200 protected units (~Rs 3.8k) and 201 unprotected units (~Rs 8.3k)
    data = client.post("/api/v1/bills/reverse", json={"bill_pkr": 6000, "disco": "IESCO"}).json()
    assert data["exact_match"] is False
    assert data["estimated_kwh"] == pytest.approx(200, abs=1)
    assert data["bill_at_estimate_pkr"] <= 6000


def test_bill_is_monotonic_in_usage():
    previous = 0.0
    for kwh in range(1, 1200, 7):
        total = bill_total(kwh, RES)
        assert total >= previous
        previous = total
