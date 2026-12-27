"""Solar generation engine: monthly kWh for a system at any location in Pakistan."""

from __future__ import annotations

import math

from app.schemas.catalog import ResolvedLocation
from app.schemas.solar import MonthlySolarForecast, PanelSetup, SolarForecastRequest, SolarForecastResponse
from app.services.catalog import _haversine_km, get_locations, resolve_location
from app.services.data_store import solar_assumptions
from app.services.solar_model import model_info, predict_kwh_per_kwp_day

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAYS_IN_MONTH = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def peak_sun_hours(location: ResolvedLocation) -> float:
    """City value, or an inverse-distance average of the 3 nearest cities for other points."""
    table = solar_assumptions()["city_peak_sun_hours"]
    if location.distance_km == 0 and location.city in table:
        return float(table[location.city])
    known = [loc for loc in get_locations() if loc.city in table]
    ranked = sorted(
        known, key=lambda loc: _haversine_km(location.latitude, location.longitude, loc.latitude, loc.longitude)
    )[:3]
    weights, total = 0.0, 0.0
    for loc in ranked:
        d = max(_haversine_km(location.latitude, location.longitude, loc.latitude, loc.longitude), 1.0)
        weights += 1 / d
        total += table[loc.city] / d
    return round(total / weights, 2) if weights else float(solar_assumptions()["default_peak_sun_hours"])


def optimal_tilt(latitude: float) -> float:
    return round(abs(latitude) * 0.9, 1)


def orientation_factor(latitude: float, setup: PanelSetup) -> float:
    """Simple loss model for tilt away from the best angle and turning away from south."""
    best = optimal_tilt(latitude)
    tilt = best if setup.tilt_deg is None else setup.tilt_deg
    tilt_loss = 0.00012 * (tilt - best) ** 2
    deviation = abs(((setup.azimuth_deg - 180) + 180) % 360 - 180)
    azimuth_loss = 0.000018 * deviation**2 * (tilt / 30)
    return round(max(0.5, 1 - tilt_loss - azimuth_loss), 4)


def monthly_kwh_per_kw(location: ResolvedLocation, setup: PanelSetup, year: int = 1) -> tuple[list[float], dict]:
    """Monthly kWh per installed kW for the given location, panel setup and system age."""
    assumptions = solar_assumptions()
    derate = (1 - setup.shading_percent / 100) * (1 - setup.degradation_percent_per_year / 100) ** (year - 1)
    orient = orientation_factor(location.latitude, setup)
    psh = peak_sun_hours(location)
    pr = assumptions["performance_ratio"]

    ml = predict_kwh_per_kwp_day(location.latitude, location.longitude)
    if ml is not None:
        daily, uncertainty = ml
        values = [daily[i] * DAYS_IN_MONTH[i] * orient * derate for i in range(12)]
        info = model_info()
        method, version = "ml", info["version"]
    else:
        seasonality = [m["factor"] for m in assumptions["monthly_seasonality"]]
        temp = assumptions["temperature_derate_by_zone"][location.climate_zone]
        values = [psh * DAYS_IN_MONTH[i] * pr * seasonality[i] * temp[i] * orient * derate for i in range(12)]
        uncertainty = assumptions["uncertainty"]
        method, version = "baseline", "baseline-v1"

    meta = {
        "method": method,
        "version": version,
        "psh": psh,
        "pr": pr,
        "orientation": orient,
        "p10": uncertainty["p10_factor"],
        "p90": uncertainty["p90_factor"],
    }
    return values, meta


def solar_hourly_shape(latitude: float, month_index: int) -> list[float]:
    """Fraction of a day's solar output in each hour (sums to 1), from day length."""
    day_of_year = sum(DAYS_IN_MONTH[:month_index]) + 15
    decl = math.radians(23.44) * math.sin(math.radians(360 / 365 * (day_of_year - 81)))
    lat = math.radians(latitude)
    cos_h = max(-1.0, min(1.0, -math.tan(lat) * math.tan(decl)))
    half_day = math.degrees(math.acos(cos_h)) / 15  # hours from solar noon to sunset
    sunrise, sunset = 12 - half_day, 12 + half_day
    shape = []
    for hour in range(24):
        mid = hour + 0.5
        if sunrise < mid < sunset:
            shape.append(math.sin(math.pi * (mid - sunrise) / (sunset - sunrise)) ** 1.3)
        else:
            shape.append(0.0)
    total = sum(shape) or 1.0
    return [s / total for s in shape]


def forecast_solar_generation(payload: SolarForecastRequest) -> SolarForecastResponse:
    location = resolve_location(payload.location_city, payload.latitude, payload.longitude)
    per_kw, meta = monthly_kwh_per_kw(location, payload, payload.year)
    kw = payload.system_capacity_kw
    monthly = [
        MonthlySolarForecast(
            month=MONTHS[i],
            generation_kwh=round(per_kw[i] * kw, 2),
            p10_kwh=round(per_kw[i] * kw * meta["p10"], 2),
            p90_kwh=round(per_kw[i] * kw * meta["p90"], 2),
        )
        for i in range(12)
    ]
    annual = round(sum(m.generation_kwh for m in monthly), 2)
    notes = []
    if meta["method"] == "baseline":
        notes.append("Uses city sun-hour and seasonal assumptions. A trained model replaces this when available.")
    else:
        notes.append(f"Uses the trained solar model ({meta['version']}).")
    if location.distance_km > 0:
        notes.append(f"Weather data taken from cities near this point (nearest: {location.nearest_known_city}).")
    notes.append("P10/P90 show a likely low and high range for the year.")

    return SolarForecastResponse(
        location=location,
        location_city=location.city,
        province=location.province,
        latitude=location.latitude,
        longitude=location.longitude,
        system_capacity_kw=kw,
        method=meta["method"],
        model_version=meta["version"],
        peak_sun_hours=meta["psh"],
        performance_ratio=meta["pr"],
        orientation_factor=meta["orientation"],
        generation_per_kw_month_kwh=round(sum(per_kw) / 12, 2),
        expected_monthly_generation_kwh=round(annual / 12, 2),
        expected_annual_generation_kwh=annual,
        annual_p10_kwh=round(annual * meta["p10"], 2),
        annual_p90_kwh=round(annual * meta["p90"], 2),
        monthly_forecast=monthly,
        confidence="high" if meta["method"] == "ml" else "medium",
        notes=notes,
    )
