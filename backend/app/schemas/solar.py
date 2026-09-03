from pydantic import BaseModel, Field


class SolarForecastRequest(BaseModel):
    location_city: str
    system_capacity_kw: float = Field(gt=0, le=100)


class MonthlySolarForecast(BaseModel):
    month: str
    generation_kwh: float


class SolarForecastResponse(BaseModel):
    location_city: str
    province: str | None
    latitude: float | None
    longitude: float | None
    system_capacity_kw: float
    peak_sun_hours: float
    performance_ratio: float
    generation_per_kw_month_kwh: float
    expected_monthly_generation_kwh: float
    expected_annual_generation_kwh: float
    monthly_forecast: list[MonthlySolarForecast]
    confidence: str
    notes: list[str]
