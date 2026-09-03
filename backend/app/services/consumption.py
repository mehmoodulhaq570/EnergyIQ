from app.core.supabase_client import is_supabase_configured, get_supabase_client
from app.schemas.catalog import Appliance
from app.schemas.consumption import (
    ApplianceConsumption,
    ConsumptionEstimateRequest,
    ConsumptionEstimateResponse,
)
from app.schemas.energy_profile import InputMode
from app.services.bill import reverse_calculate_kwh_from_bill
from app.services.catalog import get_appliances

DAYS_PER_MONTH = 30


def estimate_consumption(
    payload: ConsumptionEstimateRequest,
) -> ConsumptionEstimateResponse:
    appliances = {item.key: item for item in get_appliances()}
    notes: list[str] = []
    breakdown: list[ApplianceConsumption] = []

    if payload.input_mode == InputMode.monthly_kwh and payload.monthly_kwh is not None:
        monthly_kwh = payload.monthly_kwh
        notes.append("Used user-provided monthly kWh directly.")
        response = _response(payload, "user_kwh", monthly_kwh, breakdown, "high", notes)
        _persist(payload, response)
        return response

    if payload.input_mode == InputMode.monthly_bill and payload.monthly_bill_pkr is not None:
        customer_type = "commercial" if payload.property_type.value == "small_business" else "residential"
        estimated_kwh, effective_rate = reverse_calculate_kwh_from_bill(
            payload.monthly_bill_pkr, customer_type=customer_type
        )
        notes.append(
            f"Estimated kWh from Rs. {payload.monthly_bill_pkr:,.0f} bill "
            f"using IESCO tariff-based reverse calculation "
            f"(effective rate: Rs. {effective_rate}/kWh incl. GST)."
        )
        response = _response(
            payload, "bill_estimate", estimated_kwh, breakdown, "medium", notes,
            bill_to_kwh_rate=effective_rate,
        )
        _persist(payload, response)
        return response

    for item in payload.appliances:
        if item.quantity <= 0:
            continue

        appliance = appliances.get(item.appliance_key)
        if appliance is None:
            notes.append(f"Skipped unknown appliance: {item.appliance_key}")
            continue

        breakdown.append(_estimate_appliance(item, appliance))

    monthly_kwh = sum(item.monthly_kwh for item in breakdown)
    confidence = "high" if len(breakdown) >= 4 else "medium"
    notes.append(
        f"Estimated consumption from {len(breakdown)} appliance(s) "
        f"using power ratings, usage hours, and efficiency factors."
    )
    response = _response(payload, "appliance_estimate", monthly_kwh, breakdown, confidence, notes)
    _persist(payload, response)
    return response


def _estimate_appliance(item, appliance: Appliance) -> ApplianceConsumption:
    power_w = item.power_w or appliance.default_power_w
    daily_kwh = item.quantity * power_w * item.hours_per_day * appliance.efficiency_factor / 1000
    monthly_kwh = daily_kwh * DAYS_PER_MONTH

    return ApplianceConsumption(
        appliance_key=appliance.key,
        appliance_name=appliance.name,
        quantity=item.quantity,
        power_w=power_w,
        hours_per_day=item.hours_per_day,
        efficiency_factor=appliance.efficiency_factor,
        daily_kwh=round(daily_kwh, 2),
        monthly_kwh=round(monthly_kwh, 2),
    )


def _response(
    payload: ConsumptionEstimateRequest,
    source: str,
    monthly_kwh: float,
    breakdown: list[ApplianceConsumption],
    confidence: str,
    notes: list[str],
    bill_to_kwh_rate: float | None = None,
) -> ConsumptionEstimateResponse:
    monthly_kwh = round(monthly_kwh, 2)
    return ConsumptionEstimateResponse(
        source=source,
        location_city=payload.location_city,
        property_type=payload.property_type.value,
        days_per_month=DAYS_PER_MONTH,
        estimated_daily_kwh=round(monthly_kwh / DAYS_PER_MONTH, 2),
        estimated_monthly_kwh=monthly_kwh,
        bill_to_kwh_rate_pkr=bill_to_kwh_rate,
        appliance_breakdown=breakdown,
        confidence=confidence,
        notes=notes,
    )


def _persist(
    payload: ConsumptionEstimateRequest,
    response: ConsumptionEstimateResponse,
) -> None:
    """Save energy profile and consumption record to Supabase if configured."""
    if not is_supabase_configured():
        return

    try:
        sb = get_supabase_client()

        # 1. Insert energy profile
        profile_data = {
            "location_city": payload.location_city,
            "property_type": payload.property_type.value,
            "input_mode": payload.input_mode.value,
            "monthly_bill_pkr": payload.monthly_bill_pkr,
            "monthly_kwh": payload.monthly_kwh if payload.input_mode == InputMode.monthly_kwh else None,
        }
        profile_result = sb.table("energy_profiles").insert(profile_data).execute()
        profile_id = profile_result.data[0]["id"] if profile_result.data else None

        if not profile_id:
            return

        # 2. Insert appliance usages if in appliances mode
        if payload.input_mode == InputMode.appliances and payload.appliances:
            appliance_rows = []
            for item in payload.appliances:
                if item.quantity > 0:
                    appliance_rows.append({
                        "energy_profile_id": profile_id,
                        "appliance_key": item.appliance_key,
                        "quantity": item.quantity,
                        "hours_per_day": item.hours_per_day,
                        "power_w": item.power_w or 0,
                    })
            if appliance_rows:
                sb.table("energy_profile_appliances").insert(appliance_rows).execute()

        # 3. Insert consumption record
        source_map = {
            "user_kwh": "user_kwh",
            "bill_estimate": "bill_estimate",
            "appliance_estimate": "appliance_estimate",
        }
        sb.table("consumption_records").insert({
            "energy_profile_id": profile_id,
            "source": source_map.get(response.source, "appliance_estimate"),
            "monthly_kwh": response.estimated_monthly_kwh,
            "daily_kwh": response.estimated_daily_kwh,
        }).execute()

    except Exception:
        # Persistence failures should not break the API response.
        # In production, log this instead of silently swallowing.
        pass
