"""End-to-end scenario tests against a saved golden file.

The five requests in fixtures/scenarios.json are the example homes the
frontend offers (frontend/lib/scenarios.ts). Each runs through the full
analysis and its headline numbers are compared with fixtures/golden.json.

After an intended engine change, regenerate the golden file with:

    UPDATE_GOLDEN=1 pytest tests/test_scenarios.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest
from app.core.middleware import limiter
from app.main import app
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).parent / "fixtures"
SCENARIOS = json.loads((FIXTURES / "scenarios.json").read_text())
GOLDEN_PATH = FIXTURES / "golden.json"
UPDATE = os.environ.get("UPDATE_GOLDEN") == "1"


def headline(result: dict[str, Any]) -> dict[str, Any]:
    rec = result["recommendation"]
    return {
        "disco": result["bill"]["disco"],
        "monthly_kwh": result["consumption"]["estimated_monthly_kwh"],
        "annual_kwh": result["consumption"]["annual_kwh"],
        "peak_month": result["consumption"]["peak_month"],
        "average_monthly_bill_pkr": result["average_monthly_bill_pkr"],
        "yearly_bill_pkr": result["yearly_bill_pkr"],
        "recommended_system_kw": rec["recommended_system_kw"],
        "battery_kwh": rec["battery_kwh"],
        "system_cost_pkr": rec["system_cost_pkr"],
        "monthly_savings_pkr": rec["monthly_savings_pkr"],
        "payback_years": rec["payback_years"],
        "npv_pkr": rec["npv_pkr"],
        "self_sufficiency": rec["self_sufficiency"],
        "has_loan": rec["loan"] is not None,
    }


def close(actual: Any, expected: Any) -> bool:
    if isinstance(expected, float | int) and not isinstance(expected, bool) and actual is not None:
        return abs(float(actual) - float(expected)) <= max(0.5, abs(float(expected)) * 0.005)
    return bool(actual == expected)


@pytest.fixture(scope="module")
def results() -> dict[str, dict[str, Any]]:
    limiter.hits.clear()
    client = TestClient(app)
    out = {}
    for scenario in SCENARIOS:
        response = client.post("/api/v1/analysis", json=scenario["request"])
        assert response.status_code == 200, (scenario["id"], response.text)
        out[scenario["id"]] = headline(response.json())
    if UPDATE:
        GOLDEN_PATH.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    return out


@pytest.mark.parametrize("scenario_id", [s["id"] for s in SCENARIOS])
def test_scenario_matches_golden(results, scenario_id):
    golden = json.loads(GOLDEN_PATH.read_text())
    expected = golden[scenario_id]
    actual = results[scenario_id]
    diffs = {k: (actual.get(k), v) for k, v in expected.items() if not close(actual.get(k), v)}
    assert not diffs, f"{scenario_id} changed (actual, golden): {diffs}"


def test_scenarios_are_sensible(results):
    for sid, r in results.items():
        assert r["recommended_system_kw"] > 0, sid
        assert r["monthly_savings_pkr"] > 0, sid
        assert r["payback_years"] is not None and r["payback_years"] < 12, sid
        assert 0 < r["self_sufficiency"] <= 1, sid
    assert results["islamabad-shop"]["has_loan"]
    assert results["quetta-history"]["battery_kwh"] == 5
    assert results["multan-protected"]["recommended_system_kw"] < results["lahore-house"]["recommended_system_kw"]
