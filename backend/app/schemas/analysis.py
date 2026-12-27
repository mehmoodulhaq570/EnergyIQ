from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.advisor import AdvisorContext
from app.schemas.bill import BillEstimateResponse
from app.schemas.consumption import ConsumptionEstimateResponse
from app.schemas.energy_profile import EnergyProfileInput
from app.schemas.recommendation import SolarPreferences, SolarRecommendationResponse
from app.schemas.solar import SolarForecastResponse


class Readiness(BaseModel):
    score: int
    factors: list[str]
    message: str


class AnalysisRequest(BaseModel):
    profile: EnergyProfileInput
    solar: SolarPreferences = Field(default_factory=SolarPreferences)
    title: str | None = Field(default=None, max_length=120)
    save: bool = Field(default=True, description="Save to your history when signed in")


class AnalysisResult(BaseModel):
    readiness: Readiness
    consumption: ConsumptionEstimateResponse
    bill: BillEstimateResponse = Field(description="Bill for an average month")
    yearly_bill_pkr: float
    average_monthly_bill_pkr: float
    solar_forecast: SolarForecastResponse = Field(description="Forecast for the recommended size")
    recommendation: SolarRecommendationResponse
    advisor_context: AdvisorContext
    engine_version: str


class AnalysisResponse(AnalysisResult):
    id: str | None = None
    title: str
    saved: bool = False
    share_token: str | None = None
    created_at: datetime
    request: AnalysisRequest
    notes: list[str] = Field(default_factory=list)


class AnalysisSummary(BaseModel):
    id: str
    title: str
    location_city: str
    property_type: str
    monthly_kwh: float
    monthly_bill_pkr: float
    recommended_kw: float
    monthly_savings_pkr: float
    payback_years: float | None
    shared: bool
    created_at: datetime


class ShareResponse(BaseModel):
    share_token: str
