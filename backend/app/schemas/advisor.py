from pydantic import BaseModel, Field


class AdvisorContext(BaseModel):
    location_city: str
    property_type: str
    input_mode: str
    monthly_consumption_kwh: float
    estimated_bill_pkr: float
    recommended_solar_kw: float
    expected_solar_generation_kwh: float
    bill_after_solar_pkr: float
    monthly_savings_pkr: float
    annual_savings_pkr: float
    payback_years: float | None
    roi_percent: float
    co2_avoided_kg_year: float


class AdvisorChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    context: AdvisorContext


class AdvisorChatResponse(BaseModel):
    provider: str
    answer: str
    grounded_fields: list[str]
    notes: list[str]
