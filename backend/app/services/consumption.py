"""Energy consumption engine: turns any input mode into a 12-month kWh profile."""

from __future__ import annotations

from app.schemas.bill import BillOptions
from app.schemas.catalog import Appliance, ResolvedLocation
from app.schemas.consumption import (
    ApplianceConsumption,
    ConsumptionEstimateRequest,
    ConsumptionEstimateResponse,
    MonthlyConsumption,
)
from app.schemas.energy_profile import ApplianceUsage, EnergyProfileInput, InputMode, PropertyType
from app.services.bill import kwh_from_bill
from app.services.catalog import appliance_map, resolve_location
from app.services.data_store import usage_profiles

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAYS_IN_MONTH = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
DEFAULT_DAYTIME_SHARE = {
    PropertyType.house: 0.42,
    PropertyType.apartment: 0.4,
    PropertyType.small_business: 0.7,
}
# How strongly cooling and heating swing a whole-building bill, by property type.
SEASONAL_WEIGHTS = {
    PropertyType.house: (1.2, 0.25),
    PropertyType.apartment: (1.0, 0.2),
    PropertyType.small_business: (0.6, 0.1),
}


def season_factors(profile: str, climate_zone: str) -> list[float]:
    profiles = usage_profiles()["profiles"]
    entry = profiles.get(profile, profiles["flat"])
    return list(entry.get(climate_zone) or entry.get("all") or profiles["flat"]["all"])


def seasonal_signal(property_type: PropertyType, climate_zone: str) -> list[float]:
    """Per-month seasonal load signal (0 = no seasonal load)."""
    cool_w, heat_w = SEASONAL_WEIGHTS[property_type]
    cooling = season_factors("cooling", climate_zone)
    heating = season_factors("heating", climate_zone)
    return [cool_w * c + heat_w * h for c, h in zip(cooling, heating)]


def seasonal_shape(property_type: PropertyType, climate_zone: str) -> list[float]:
    """12 monthly multipliers with an average of 1."""
    raw = [1 + s for s in seasonal_signal(property_type, climate_zone)]
    mean = sum(raw) / 12
    return [r / mean for r in raw]


def bill_options(profile: EnergyProfileInput, location: ResolvedLocation) -> BillOptions:
    return BillOptions(
        customer_type=profile.customer_type,  # type: ignore[arg-type]
        disco=profile.disco or location.disco,
        is_protected=profile.is_protected,
        connection_phase=profile.connection_phase,
        is_tax_filer=profile.is_tax_filer,
    )


def estimate_consumption(payload: ConsumptionEstimateRequest | EnergyProfileInput) -> ConsumptionEstimateResponse:
    location = resolve_location(payload.location_city, payload.latitude, payload.longitude)
    notes: list[str] = []
    breakdown: list[ApplianceConsumption] = []
    sources = ["estimate"] * 12
    daytime_share = DEFAULT_DAYTIME_SHARE[payload.property_type]
    rate: float | None = None

    if payload.input_mode == InputMode.monthly_kwh:
        assert payload.monthly_kwh is not None
        profile = _profile_from_single(payload.monthly_kwh, payload, location, sources)
        source, confidence = "user_kwh", "high"
        notes.append("Used the monthly kWh you entered and spread it over the year with a seasonal pattern.")

    elif payload.input_mode == InputMode.monthly_bill:
        assert payload.monthly_bill_pkr is not None
        kwh, exact = kwh_from_bill(payload.monthly_bill_pkr, bill_options(payload, location))
        rate = round(payload.monthly_bill_pkr / kwh, 2)
        profile = _profile_from_single(kwh, payload, location, sources)
        source, confidence = "bill_estimate", "medium"
        notes.append(
            f"Worked back from a Rs. {payload.monthly_bill_pkr:,.0f} bill to about {kwh:,.0f} kWh "
            f"(Rs. {rate}/kWh including charges and taxes)."
        )
        if not exact:
            notes.append("That amount falls between two tariff slabs, so the closest lower usage was used.")

    elif payload.input_mode == InputMode.history:
        profile, sources = _profile_from_history(payload, location)
        source = "history"
        confidence = "high" if len(payload.history) >= 6 else "medium"
        notes.append(
            f"Used {len(payload.history)} month(s) of readings; other months follow your city's seasonal pattern."
        )

    else:
        profile, breakdown, daytime_share = _profile_from_appliances(payload.appliances, location, notes)
        source = "appliance_estimate"
        confidence = "high" if len(breakdown) >= 4 else "medium"
        notes.append(
            f"Estimated from {len(breakdown)} appliance(s) using power, hours, how often each one runs, "
            f"and when in the year it is used."
        )

    annual = round(sum(profile), 2)
    average = round(annual / 12, 2)
    peak_i = max(range(12), key=lambda i: profile[i])
    low_i = min(range(12), key=lambda i: profile[i])

    return ConsumptionEstimateResponse(
        source=source,
        location=location,
        location_city=location.city,
        property_type=payload.property_type.value,
        estimated_monthly_kwh=average,
        estimated_daily_kwh=round(annual / 365, 2),
        annual_kwh=annual,
        peak_month=MONTHS[peak_i],
        peak_month_kwh=round(profile[peak_i], 2),
        low_month=MONTHS[low_i],
        low_month_kwh=round(profile[low_i], 2),
        monthly_profile=[
            MonthlyConsumption(month=MONTHS[i], month_number=i + 1, kwh=round(profile[i], 2), source=sources[i])
            for i in range(12)
        ],
        daytime_share=round(daytime_share, 3),
        bill_to_kwh_rate_pkr=rate,
        appliance_breakdown=breakdown,
        confidence=confidence,
        notes=notes,
    )


def _profile_from_single(
    kwh: float, payload: EnergyProfileInput, location: ResolvedLocation, sources: list[str]
) -> list[float]:
    shape = seasonal_shape(payload.property_type, location.climate_zone)
    if payload.reference_month:
        i = payload.reference_month - 1
        sources[i] = "reading"
        scale = kwh / shape[i]
    else:
        scale = kwh
    return [scale * s for s in shape]


def _history_kwh(payload: EnergyProfileInput, location: ResolvedLocation) -> dict[int, float]:
    options = bill_options(payload, location)
    readings: dict[int, float] = {}
    for reading in payload.history:
        if reading.kwh is not None:
            readings[reading.month - 1] = reading.kwh
        else:
            assert reading.bill_pkr is not None
            readings[reading.month - 1] = kwh_from_bill(reading.bill_pkr, options)[0]
    return readings


def _profile_from_history(payload: EnergyProfileInput, location: ResolvedLocation) -> tuple[list[float], list[str]]:
    """Fit kwh = base + seasonal * signal to the readings, then fill missing months."""
    readings = _history_kwh(payload, location)
    signal = seasonal_signal(payload.property_type, location.climate_zone)
    xs = [signal[i] for i in readings]
    ys = list(readings.values())
    n = len(xs)
    mean_x, mean_y = sum(xs) / n, sum(ys) / n
    var_x = sum((x - mean_x) ** 2 for x in xs)

    if n >= 2 and var_x > 1e-6:
        slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / var_x
        slope = max(slope, 0.0)
        base = max(mean_y - slope * mean_x, 0.0)
    else:
        # One reading (or readings with the same seasonal signal): use the default shape.
        shape = [1 + s for s in signal]
        ratio = mean_y / (sum(shape[i] for i in readings) / n)
        base, slope = ratio, ratio

    profile = [readings.get(i, base + slope * signal[i]) for i in range(12)]
    sources = ["reading" if i in readings else "estimate" for i in range(12)]
    return profile, sources


def _appliance_monthly(item: ApplianceUsage, appliance: Appliance, climate_zone: str) -> list[float]:
    power_w = item.power_w or appliance.default_power_w
    factors = season_factors(appliance.season_profile, climate_zone)
    daily_kwh = item.quantity * power_w * item.hours_per_day * appliance.duty_cycle / 1000
    return [daily_kwh * DAYS_IN_MONTH[i] * factors[i] for i in range(12)]


def _profile_from_appliances(
    usages: list[ApplianceUsage], location: ResolvedLocation, notes: list[str]
) -> tuple[list[float], list[ApplianceConsumption], float]:
    catalog = appliance_map()
    profile = [0.0] * 12
    rows: list[tuple[ApplianceUsage, Appliance, list[float]]] = []

    for item in usages:
        if item.quantity <= 0 or item.hours_per_day <= 0:
            continue
        appliance = catalog.get(item.appliance_key)
        if appliance is None:
            notes.append(f"Skipped unknown appliance: {item.appliance_key}")
            continue
        monthly = _appliance_monthly(item, appliance, location.climate_zone)
        rows.append((item, appliance, monthly))
        profile = [a + b for a, b in zip(profile, monthly)]

    annual = sum(profile) or 1.0
    daytime_kwh = sum(sum(m) * a.daytime_share for _, a, m in rows)
    daytime_share = daytime_kwh / annual if rows else 0.42

    breakdown = [
        ApplianceConsumption(
            appliance_key=a.key,
            appliance_name=a.name,
            category=a.category,
            quantity=item.quantity,
            power_w=item.power_w or a.default_power_w,
            hours_per_day=item.hours_per_day,
            duty_cycle=a.duty_cycle,
            season_profile=a.season_profile,
            average_monthly_kwh=round(sum(m) / 12, 2),
            peak_month_kwh=round(max(m), 2),
            share_percent=round(sum(m) / annual * 100, 1),
        )
        for item, a, m in rows
    ]
    breakdown.sort(key=lambda b: b.average_monthly_kwh, reverse=True)
    return profile, breakdown, daytime_share
