from pydantic import BaseModel, Field

from app.schemas.energy_profile import EnergyProfilePreviewRequest


class ApplianceConsumption(BaseModel):
    appliance_key: str
    appliance_name: str
    quantity: int
    power_w: int
    hours_per_day: float
    efficiency_factor: float
    daily_kwh: float
    monthly_kwh: float


class ConsumptionEstimateRequest(EnergyProfilePreviewRequest):
    pass


class ConsumptionEstimateResponse(BaseModel):
    source: str
    location_city: str
    property_type: str
    days_per_month: int
    estimated_daily_kwh: float = Field(ge=0)
    estimated_monthly_kwh: float = Field(ge=0)
    bill_to_kwh_rate_pkr: float | None = None
    appliance_breakdown: list[ApplianceConsumption]
    confidence: str
    notes: list[str]
