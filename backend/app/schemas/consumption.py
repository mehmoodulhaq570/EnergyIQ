from pydantic import BaseModel, Field

from app.schemas.catalog import ResolvedLocation
from app.schemas.energy_profile import EnergyProfileInput


class ApplianceConsumption(BaseModel):
    appliance_key: str
    appliance_name: str
    category: str
    quantity: int
    power_w: int
    hours_per_day: float
    duty_cycle: float
    season_profile: str
    average_monthly_kwh: float
    peak_month_kwh: float
    share_percent: float


class MonthlyConsumption(BaseModel):
    month: str
    month_number: int
    kwh: float
    source: str = Field(description="'reading' for a value the user gave, 'estimate' otherwise")


class ConsumptionEstimateRequest(EnergyProfileInput):
    pass


class ConsumptionEstimateResponse(BaseModel):
    source: str
    location: ResolvedLocation
    location_city: str
    property_type: str
    estimated_monthly_kwh: float = Field(ge=0, description="Average month over the year")
    estimated_daily_kwh: float = Field(ge=0)
    annual_kwh: float = Field(ge=0)
    peak_month: str
    peak_month_kwh: float
    low_month: str
    low_month_kwh: float
    monthly_profile: list[MonthlyConsumption]
    daytime_share: float = Field(ge=0, le=1, description="Share of daily use between 7:00 and 18:00")
    bill_to_kwh_rate_pkr: float | None = None
    appliance_breakdown: list[ApplianceConsumption]
    confidence: str
    notes: list[str]
