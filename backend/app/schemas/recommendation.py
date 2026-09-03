from pydantic import BaseModel, Field


class SolarRecommendationRequest(BaseModel):
    location_city: str
    monthly_consumption_kwh: float = Field(gt=0)
    current_monthly_bill_pkr: float = Field(gt=0)
    customer_type: str = "residential"
    cost_per_kw_pkr: float = Field(default=190000, gt=0)
    max_offset_ratio: float = Field(default=0.95, gt=0, le=1)
    co2_factor_kg_per_kwh: float = Field(default=0.42, gt=0)


class SolarCandidate(BaseModel):
    system_capacity_kw: float
    expected_generation_kwh: float
    usable_generation_kwh: float
    offset_ratio: float
    estimated_bill_after_solar_pkr: float
    monthly_savings_pkr: float
    annual_savings_pkr: float
    system_cost_pkr: float
    payback_years: float | None
    roi_percent: float
    co2_avoided_kg_month: float


class SolarRecommendationResponse(BaseModel):
    location_city: str
    recommended_system_kw: float
    expected_generation_kwh: float
    usable_generation_kwh: float
    current_monthly_bill_pkr: float
    estimated_bill_after_solar_pkr: float
    monthly_savings_pkr: float
    annual_savings_pkr: float
    system_cost_pkr: float
    payback_years: float | None
    roi_percent: float
    co2_avoided_kg_month: float
    co2_avoided_kg_year: float
    candidates: list[SolarCandidate]
    assumptions: dict[str, float]
    notes: list[str]
