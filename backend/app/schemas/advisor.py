from typing import Literal

from pydantic import BaseModel, Field


class ApplianceShare(BaseModel):
    name: str
    share_percent: float
    average_monthly_kwh: float


class BatteryChoice(BaseModel):
    battery_kwh: float
    system_cost_pkr: float
    payback_years: float | None
    backup_hours: float


class AdvisorContext(BaseModel):
    """Structured EnergyIQ results. The advisor may only quote numbers from here or from tools."""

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

    disco: str | None = None
    peak_month: str | None = None
    peak_month_kwh: float | None = None
    yearly_bill_pkr: float | None = None
    slab_label: str | None = None
    top_appliances: list[ApplianceShare] = Field(default_factory=list)
    battery_kwh: float = 0
    system_cost_pkr: float | None = None
    npv_pkr: float | None = None
    self_sufficiency: float | None = None
    metering_mode: str | None = None
    export_rate_pkr_per_kwh: float | None = None
    reasons: list[str] = Field(default_factory=list)
    battery_options: list[BatteryChoice] = Field(default_factory=list)
    engine_inputs: dict | None = Field(
        default=None, description="Inputs that let the advisor re-run the engines for what-if questions"
    )


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=4000)


class AdvisorChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    context: AdvisorContext
    history: list[ChatTurn] = Field(default_factory=list, max_length=20)
    language: Literal["auto", "en", "ur"] = "auto"
    analysis_id: str | None = None
    session_id: str | None = None


class AdvisorChatResponse(BaseModel):
    provider: str
    answer: str
    grounded: bool = True
    grounded_fields: list[str]
    tools_used: list[str] = Field(default_factory=list)
    session_id: str | None = None
    notes: list[str]
