"""Runs the full EnergyIQ pipeline in one call."""

from __future__ import annotations

from app.schemas.advisor import AdvisorContext, ApplianceShare, BatteryChoice
from app.schemas.analysis import AnalysisRequest, AnalysisResult, Readiness
from app.schemas.bill import BillEstimateRequest
from app.schemas.recommendation import SolarRecommendationRequest
from app.schemas.solar import SolarForecastRequest
from app.services.bill import estimate_bill
from app.services.consumption import bill_options, estimate_consumption
from app.services.readiness import readiness_message, readiness_score
from app.services.recommendation import recommend_solar_system
from app.services.solar import forecast_solar_generation

ENGINE_VERSION = "2.0.0"


def run_analysis(request: AnalysisRequest) -> AnalysisResult:
    profile = request.profile
    score, factors = readiness_score(profile)
    consumption = estimate_consumption(profile)
    location = consumption.location
    options = bill_options(profile, location)

    bill = estimate_bill(BillEstimateRequest(monthly_kwh=consumption.estimated_monthly_kwh, **options.model_dump()))

    rec_request = SolarRecommendationRequest(
        **request.solar.model_dump(),
        location_city=location.city if location.distance_km == 0 else profile.location_city,
        latitude=location.latitude,
        longitude=location.longitude,
        property_type=profile.property_type,
        monthly_consumption_kwh=consumption.estimated_monthly_kwh,
        monthly_profile_kwh=[m.kwh for m in consumption.monthly_profile],
        daytime_share=consumption.daytime_share,
        customer_type=options.customer_type,
        disco=options.disco,
        is_protected=profile.is_protected,
        connection_phase=profile.connection_phase,
        is_tax_filer=profile.is_tax_filer,
    )
    rec = recommend_solar_system(rec_request)

    forecast = forecast_solar_generation(
        SolarForecastRequest(
            **request.solar.model_dump(
                include={"tilt_deg", "azimuth_deg", "shading_percent", "degradation_percent_per_year"}
            ),
            location_city=location.city,
            latitude=location.latitude,
            longitude=location.longitude,
            system_capacity_kw=rec.recommended_system_kw,
        )
    )

    yearly_bill = round(sum(m.bill_before_pkr for m in rec.monthly_detail), 0)
    context = AdvisorContext(
        location_city=location.city,
        property_type=profile.property_type.value,
        input_mode=profile.input_mode.value,
        monthly_consumption_kwh=consumption.estimated_monthly_kwh,
        estimated_bill_pkr=rec.current_monthly_bill_pkr,
        recommended_solar_kw=rec.recommended_system_kw,
        expected_solar_generation_kwh=rec.expected_generation_kwh,
        bill_after_solar_pkr=rec.estimated_bill_after_solar_pkr,
        monthly_savings_pkr=rec.monthly_savings_pkr,
        annual_savings_pkr=rec.annual_savings_pkr,
        payback_years=rec.payback_years,
        roi_percent=rec.roi_percent,
        co2_avoided_kg_year=rec.co2_avoided_kg_year,
        disco=bill.disco,
        peak_month=consumption.peak_month,
        peak_month_kwh=consumption.peak_month_kwh,
        yearly_bill_pkr=yearly_bill,
        slab_label=bill.slab_label,
        top_appliances=[
            ApplianceShare(
                name=a.appliance_name, share_percent=a.share_percent, average_monthly_kwh=a.average_monthly_kwh
            )
            for a in consumption.appliance_breakdown[:5]
        ],
        battery_kwh=rec.battery_kwh,
        system_cost_pkr=rec.system_cost_pkr,
        npv_pkr=rec.npv_pkr,
        self_sufficiency=rec.self_sufficiency,
        metering_mode=rec.metering_mode,
        export_rate_pkr_per_kwh=float(rec.assumptions["export_rate_pkr_per_kwh"]),
        reasons=rec.reasons,
        engine_inputs=rec_request.model_dump(mode="json"),
        battery_options=[
            BatteryChoice(
                battery_kwh=b.battery_kwh,
                system_cost_pkr=b.system_cost_pkr,
                payback_years=b.payback_years,
                backup_hours=b.backup_hours,
            )
            for b in rec.battery_options
        ],
    )

    return AnalysisResult(
        readiness=Readiness(score=score, factors=factors, message=readiness_message(score)),
        consumption=consumption,
        bill=bill,
        yearly_bill_pkr=yearly_bill,
        average_monthly_bill_pkr=rec.current_monthly_bill_pkr,
        solar_forecast=forecast,
        recommendation=rec,
        advisor_context=context,
        engine_version=ENGINE_VERSION,
    )


def default_title(request: AnalysisRequest, city: str) -> str:
    kinds = {"house": "House", "apartment": "Apartment", "small_business": "Business"}
    return request.title or f"{kinds[request.profile.property_type.value]} in {city}"
