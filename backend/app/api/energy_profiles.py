from fastapi import APIRouter

from app.schemas.energy_profile import (
    EnergyProfilePreviewRequest,
    EnergyProfilePreviewResponse,
    InputMode,
)

router = APIRouter(prefix="/energy-profiles", tags=["energy profiles"])


@router.post("/preview", response_model=EnergyProfilePreviewResponse)
def preview_energy_profile(
    payload: EnergyProfilePreviewRequest,
) -> EnergyProfilePreviewResponse:
    score, factors = _calculate_readiness_score(payload)
    next_engine = _determine_next_engine(payload)
    accepted = len([item for item in payload.appliances if item.quantity > 0])

    message = _readiness_message(score, payload.input_mode, factors)

    return EnergyProfilePreviewResponse(
        location_city=payload.location_city,
        property_type=payload.property_type,
        input_mode=payload.input_mode,
        data_readiness_score=score,
        next_engine=next_engine,
        message=message,
        accepted_appliances=accepted,
    )


def _calculate_readiness_score(
    payload: EnergyProfilePreviewRequest,
) -> tuple[int, list[str]]:
    """Calculate data readiness based on actual input quality factors."""
    score = 50  # base score for having location + property type
    factors: list[str] = []

    if payload.input_mode == InputMode.monthly_kwh and payload.monthly_kwh:
        score += 40
        factors.append("direct_kwh")
        if payload.monthly_kwh > 0:
            score += 5
            factors.append("positive_value")

    elif payload.input_mode == InputMode.monthly_bill and payload.monthly_bill_pkr:
        score += 25  # bill requires reverse calc, so less certain than direct kWh
        factors.append("bill_amount")
        if payload.monthly_bill_pkr > 5000:
            score += 5
            factors.append("realistic_bill")
        if payload.monthly_bill_pkr > 50000:
            score += 5
            factors.append("high_consumption_profile")

    elif payload.input_mode == InputMode.appliances and payload.appliances:
        active = [a for a in payload.appliances if a.quantity > 0]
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

        # Bonus for custom power ratings (user knows their appliances well)
        custom_power = sum(1 for a in active if a.power_w is not None)
        if custom_power > 0:
            score += 5
            factors.append("custom_power_ratings")

        # Bonus for varied usage hours (not all defaults)
        custom_hours = sum(1 for a in active if a.hours_per_day != 0)
        if custom_hours >= 3:
            score += 5
            factors.append("detailed_usage")

    # Cap at 100
    return min(score, 100), factors


def _determine_next_engine(payload: EnergyProfilePreviewRequest) -> str:
    if payload.input_mode == InputMode.monthly_kwh:
        return "Pakistan Electricity Bill Engine"
    return "Energy Consumption Engine"


def _readiness_message(score: int, mode: InputMode, factors: list[str]) -> str:
    if score >= 85:
        return "Excellent data quality. EnergyIQ can produce highly accurate estimates."
    if score >= 70:
        return "Good data quality. Adding more appliance detail will improve accuracy."
    if score >= 55:
        return "Basic data provided. Consider adding appliance-level detail for better results."
    return "Limited data. Results will be approximate — add more information for better accuracy."
