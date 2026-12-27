"""Data readiness score: how much the user's input can be trusted."""

from app.schemas.energy_profile import EnergyProfileInput, InputMode
from app.services.catalog import appliance_map


def readiness_score(payload: EnergyProfileInput) -> tuple[int, list[str]]:
    score = 50  # location + property type
    factors: list[str] = []

    if payload.input_mode == InputMode.monthly_kwh:
        score += 35
        factors.append("direct_kwh")
        if payload.reference_month:
            score += 5
            factors.append("known_month")

    elif payload.input_mode == InputMode.monthly_bill:
        score += 25  # needs a reverse calculation, so less certain than kWh
        factors.append("bill_amount")
        if payload.reference_month:
            score += 5
            factors.append("known_month")
        if payload.is_protected is not None:
            score += 5
            factors.append("protected_status_known")

    elif payload.input_mode == InputMode.history:
        months = len(payload.history)
        factors.append(f"{months}_months_history")
        score += min(45, 20 + months * 4)
        if any(r.kwh is not None for r in payload.history):
            score += 5
            factors.append("kwh_readings")

    else:
        catalog = appliance_map()
        active = [a for a in payload.appliances if a.quantity > 0 and a.appliance_key in catalog]
        count = len(active)
        factors.append(f"{count}_appliances")
        if count >= 1:
            score += 10
        if count >= 3:
            score += 10
            factors.append("good_coverage")
        if count >= 5:
            score += 10
            factors.append("excellent_coverage")
        if count >= 8:
            score += 5
        if any(a.power_w is not None for a in active):
            score += 5
            factors.append("custom_power_ratings")
        changed_hours = sum(
            1 for a in active if abs(a.hours_per_day - catalog[a.appliance_key].typical_hours_per_day) > 1e-6
        )
        if changed_hours >= 3:
            score += 5
            factors.append("detailed_usage")

    return min(score, 100), factors


def readiness_message(score: int) -> str:
    if score >= 85:
        return "Excellent data quality. EnergyIQ can produce highly accurate estimates."
    if score >= 70:
        return "Good data quality. More detail (appliances or past bills) will improve accuracy."
    if score >= 55:
        return "Basic data provided. Add past bills or appliance detail for better results."
    return "Limited data. Results will be approximate; add more information for better accuracy."
