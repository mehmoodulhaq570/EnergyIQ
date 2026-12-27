from pydantic import BaseModel, Field

from app.schemas.catalog import ResolvedLocation


class PanelSetup(BaseModel):
    tilt_deg: float | None = Field(default=None, ge=0, le=90, description="Empty = best tilt for the latitude")
    azimuth_deg: float = Field(default=180, ge=0, le=360, description="180 = facing south")
    shading_percent: float = Field(default=0, ge=0, le=90)
    degradation_percent_per_year: float = Field(default=0.5, ge=0, le=5)


class SolarForecastRequest(PanelSetup):
    location_city: str | None = Field(default=None, max_length=80)
    latitude: float | None = None
    longitude: float | None = None
    system_capacity_kw: float = Field(gt=0, le=1000)
    year: int = Field(default=1, ge=1, le=40, description="System age in years (for degradation)")


class MonthlySolarForecast(BaseModel):
    month: str
    generation_kwh: float
    p10_kwh: float
    p90_kwh: float


class SolarForecastResponse(BaseModel):
    location: ResolvedLocation
    location_city: str
    province: str | None
    latitude: float | None
    longitude: float | None
    system_capacity_kw: float
    method: str = Field(description="'ml' when the trained model is used, otherwise 'baseline'")
    model_version: str
    peak_sun_hours: float
    performance_ratio: float
    orientation_factor: float
    generation_per_kw_month_kwh: float
    expected_monthly_generation_kwh: float
    expected_annual_generation_kwh: float
    annual_p10_kwh: float
    annual_p90_kwh: float
    monthly_forecast: list[MonthlySolarForecast]
    confidence: str
    notes: list[str]
