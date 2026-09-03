from app.schemas.bill import BillEstimateRequest
from app.schemas.recommendation import (
    SolarCandidate,
    SolarRecommendationRequest,
    SolarRecommendationResponse,
)
from app.schemas.solar import SolarForecastRequest
from app.services.bill import estimate_bill
from app.services.solar import forecast_solar_generation

CANDIDATE_SYSTEMS_KW = [3, 4, 5, 6, 7, 8, 9, 10]


def recommend_solar_system(
    payload: SolarRecommendationRequest,
) -> SolarRecommendationResponse:
    candidates = [_evaluate_candidate(payload, capacity) for capacity in CANDIDATE_SYSTEMS_KW]
    viable = [item for item in candidates if item.monthly_savings_pkr > 0]
    recommended = min(
        viable or candidates,
        key=lambda item: (
            item.payback_years if item.payback_years is not None else 999,
            abs(item.offset_ratio - 0.9),
        ),
    )

    return SolarRecommendationResponse(
        location_city=payload.location_city,
        recommended_system_kw=recommended.system_capacity_kw,
        expected_generation_kwh=recommended.expected_generation_kwh,
        usable_generation_kwh=recommended.usable_generation_kwh,
        current_monthly_bill_pkr=round(payload.current_monthly_bill_pkr, 2),
        estimated_bill_after_solar_pkr=recommended.estimated_bill_after_solar_pkr,
        monthly_savings_pkr=recommended.monthly_savings_pkr,
        annual_savings_pkr=recommended.annual_savings_pkr,
        system_cost_pkr=recommended.system_cost_pkr,
        payback_years=recommended.payback_years,
        roi_percent=recommended.roi_percent,
        co2_avoided_kg_month=recommended.co2_avoided_kg_month,
        co2_avoided_kg_year=round(recommended.co2_avoided_kg_month * 12, 2),
        candidates=candidates,
        assumptions={
            "cost_per_kw_pkr": payload.cost_per_kw_pkr,
            "max_offset_ratio": payload.max_offset_ratio,
            "co2_factor_kg_per_kwh": payload.co2_factor_kg_per_kwh,
        },
        notes=[
            "Recommendation compares 3-10 kW candidate systems using EnergyIQ solar and bill engines.",
            "Savings are capped by usable self-consumption/net offset assumptions for the MVP.",
            "Battery cost, export tariff, financing, inverter replacement, and degradation are future refinements.",
        ],
    )


def _evaluate_candidate(
    payload: SolarRecommendationRequest,
    capacity_kw: float,
) -> SolarCandidate:
    solar = forecast_solar_generation(
        SolarForecastRequest(
            location_city=payload.location_city,
            system_capacity_kw=capacity_kw,
        )
    )
    max_usable = payload.monthly_consumption_kwh * payload.max_offset_ratio
    usable_generation = round(min(solar.expected_monthly_generation_kwh, max_usable), 2)
    remaining_kwh = max(payload.monthly_consumption_kwh - usable_generation, 1)
    bill_after_solar = estimate_bill(
        BillEstimateRequest(
            monthly_kwh=remaining_kwh,
            customer_type=payload.customer_type,
            is_protected=False if payload.customer_type == "residential" else None,
            include_placeholders=True,
        )
    )

    monthly_savings = round(
        max(payload.current_monthly_bill_pkr - bill_after_solar.estimated_bill_pkr, 0),
        2,
    )
    annual_savings = round(monthly_savings * 12, 2)
    system_cost = round(capacity_kw * payload.cost_per_kw_pkr, 2)
    payback_years = round(system_cost / annual_savings, 2) if annual_savings > 0 else None
    roi_percent = round((annual_savings / system_cost) * 100, 2) if system_cost > 0 else 0

    return SolarCandidate(
        system_capacity_kw=capacity_kw,
        expected_generation_kwh=solar.expected_monthly_generation_kwh,
        usable_generation_kwh=usable_generation,
        offset_ratio=round(usable_generation / payload.monthly_consumption_kwh, 3),
        estimated_bill_after_solar_pkr=bill_after_solar.estimated_bill_pkr,
        monthly_savings_pkr=monthly_savings,
        annual_savings_pkr=annual_savings,
        system_cost_pkr=system_cost,
        payback_years=payback_years,
        roi_percent=roi_percent,
        co2_avoided_kg_month=round(usable_generation * payload.co2_factor_kg_per_kwh, 2),
    )
