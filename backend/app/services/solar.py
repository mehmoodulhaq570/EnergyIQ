import json
from typing import Any

from app.core.paths import DATA_DIR
from app.schemas.catalog import Location
from app.schemas.solar import (
    MonthlySolarForecast,
    SolarForecastRequest,
    SolarForecastResponse,
)
from app.services.catalog import get_locations

DAYS_PER_MONTH = 30


def forecast_solar_generation(payload: SolarForecastRequest) -> SolarForecastResponse:
    assumptions = _load_assumptions()
    location = _find_location(payload.location_city)
    peak_sun_hours = assumptions["city_peak_sun_hours"].get(
        payload.location_city,
        assumptions["default_peak_sun_hours"],
    )
    performance_ratio = assumptions["performance_ratio"]

    generation_per_kw = round(peak_sun_hours * DAYS_PER_MONTH * performance_ratio, 2)
    expected_monthly = round(generation_per_kw * payload.system_capacity_kw, 2)

    monthly_forecast = [
        MonthlySolarForecast(
            month=item["month"],
            generation_kwh=round(expected_monthly * item["factor"], 2),
        )
        for item in assumptions["monthly_seasonality"]
    ]
    annual_generation = round(sum(item.generation_kwh for item in monthly_forecast), 2)

    return SolarForecastResponse(
        location_city=payload.location_city,
        province=location.province if location else None,
        latitude=location.latitude if location else None,
        longitude=location.longitude if location else None,
        system_capacity_kw=payload.system_capacity_kw,
        peak_sun_hours=peak_sun_hours,
        performance_ratio=performance_ratio,
        generation_per_kw_month_kwh=generation_per_kw,
        expected_monthly_generation_kwh=expected_monthly,
        expected_annual_generation_kwh=annual_generation,
        monthly_forecast=monthly_forecast,
        confidence="medium",
        notes=[
            "Phase 4 MVP uses city peak-sun-hour assumptions and seasonal factors.",
            "NASA POWER, PVGIS/pvlib, XGBoost, and Joblib model artifacts will replace or calibrate this baseline in the ML upgrade.",
        ],
    )


def _load_assumptions() -> dict[str, Any]:
    path = DATA_DIR / "solar" / "solar_assumptions.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _find_location(city: str) -> Location | None:
    return next((location for location in get_locations() if location.city == city), None)
