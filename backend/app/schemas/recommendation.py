from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.bill import CustomerType, Phase
from app.schemas.catalog import ResolvedLocation
from app.schemas.energy_profile import PropertyType
from app.schemas.solar import PanelSetup

MeteringMode = Literal["net_billing", "net_metering", "none"]
Goal = Literal["max_savings", "fastest_payback", "max_independence"]


class Financing(BaseModel):
    down_payment_percent: float = Field(default=20, ge=0, le=100)
    markup_percent: float = Field(default=18, ge=0, le=60, description="Yearly bank markup")
    tenure_years: int = Field(default=5, ge=1, le=15)


class SolarPreferences(PanelSetup):
    """User choices for the system. Every field has a sensible default."""

    goal: Goal = "max_savings"
    metering_mode: MeteringMode = "net_billing"
    export_rate_pkr_per_kwh: float | None = Field(default=None, ge=0, le=100)
    inverter_type: Literal["on_grid", "hybrid"] = "on_grid"
    battery_kwh: float = Field(default=0, ge=0, le=200)
    load_shedding_hours_per_day: float = Field(default=0, ge=0, le=24)
    roof_area_m2: float | None = Field(default=None, gt=0, le=100000)
    sanctioned_load_kw: float | None = Field(default=None, gt=0, le=1000)
    min_system_kw: float | None = Field(default=None, gt=0, le=1000)
    max_system_kw: float | None = Field(default=None, gt=0, le=1000)
    cost_per_kw_pkr: float | None = Field(default=None, gt=0, description="Turnkey price per kW; overrides the parts")
    battery_pkr_per_kwh: float | None = Field(default=None, gt=0)
    fixed_costs_pkr: float | None = Field(default=None, ge=0)
    tariff_escalation_percent: float | None = Field(default=None, ge=-10, le=50)
    discount_rate_percent: float | None = Field(default=None, ge=0, le=50)
    analysis_years: int | None = Field(default=None, ge=5, le=30)
    co2_factor_kg_per_kwh: float | None = Field(default=None, gt=0, le=2)
    financing: Financing | None = None


class SolarRecommendationRequest(SolarPreferences):
    location_city: str | None = Field(default=None, max_length=80)
    latitude: float | None = None
    longitude: float | None = None
    property_type: PropertyType = PropertyType.house
    monthly_consumption_kwh: float = Field(gt=0, le=100000, description="Average month")
    monthly_profile_kwh: list[float] | None = Field(default=None, description="12 values, Jan..Dec")
    daytime_share: float | None = Field(default=None, ge=0, le=1)
    current_monthly_bill_pkr: float | None = Field(default=None, gt=0, description="For reference only")

    customer_type: CustomerType | None = None
    disco: str | None = Field(default=None, max_length=10)
    is_protected: bool | None = None
    connection_phase: Phase = "single"
    is_tax_filer: bool = True

    @field_validator("monthly_profile_kwh")
    @classmethod
    def twelve_months(cls, value: list[float] | None) -> list[float] | None:
        if value is not None and (len(value) != 12 or any(v < 0 for v in value)):
            raise ValueError("monthly_profile_kwh needs 12 non-negative values")
        return value


class SolarCandidate(BaseModel):
    system_capacity_kw: float
    battery_kwh: float
    expected_generation_kwh: float = Field(description="Average month")
    usable_generation_kwh: float = Field(description="Average month of solar used on site")
    exported_kwh: float = Field(description="Average month")
    offset_ratio: float = Field(description="Share of yearly use covered by solar (used + exported)")
    self_sufficiency: float = Field(description="Share of yearly use supplied directly by solar")
    estimated_bill_after_solar_pkr: float
    monthly_savings_pkr: float
    annual_savings_pkr: float
    system_cost_pkr: float
    payback_years: float | None
    roi_percent: float
    npv_pkr: float
    irr_percent: float | None
    lifetime_savings_pkr: float
    co2_avoided_kg_month: float
    fits_roof: bool = True


class MonthlySolarDetail(BaseModel):
    month: str
    load_kwh: float
    generation_kwh: float
    self_consumed_kwh: float
    imported_kwh: float
    exported_kwh: float
    bill_before_pkr: float
    bill_after_pkr: float


class CashFlowYear(BaseModel):
    year: int
    savings_pkr: float
    costs_pkr: float
    net_pkr: float
    cumulative_pkr: float


class BatteryOption(BaseModel):
    battery_kwh: float
    system_cost_pkr: float
    annual_savings_pkr: float
    payback_years: float | None
    npv_pkr: float
    self_sufficiency: float
    backup_hours: float


class LoanSummary(BaseModel):
    principal_pkr: float
    down_payment_pkr: float
    monthly_installment_pkr: float
    total_markup_pkr: float
    average_monthly_savings_pkr: float
    monthly_net_pkr: float = Field(description="Savings minus installment; negative = you pay extra each month")


class CostBreakdown(BaseModel):
    panels_pkr: float
    inverter_pkr: float
    structure_and_wiring_pkr: float
    installation_pkr: float
    battery_pkr: float
    fixed_costs_pkr: float
    total_pkr: float


class SolarRecommendationResponse(BaseModel):
    location: ResolvedLocation
    location_city: str
    goal: Goal
    metering_mode: MeteringMode
    recommended_system_kw: float
    battery_kwh: float
    panel_count: int
    roof_area_needed_m2: float
    expected_generation_kwh: float
    usable_generation_kwh: float
    exported_kwh: float
    current_monthly_bill_pkr: float
    estimated_bill_after_solar_pkr: float
    monthly_savings_pkr: float
    annual_savings_pkr: float
    system_cost_pkr: float
    cost_breakdown: CostBreakdown
    payback_years: float | None
    roi_percent: float
    npv_pkr: float
    irr_percent: float | None
    lifetime_savings_pkr: float
    self_sufficiency: float
    grid_dependency: float
    co2_avoided_kg_month: float
    co2_avoided_kg_year: float
    backup_hours: float
    reasons: list[str]
    candidates: list[SolarCandidate]
    monthly_detail: list[MonthlySolarDetail]
    cash_flow: list[CashFlowYear]
    battery_options: list[BatteryOption]
    loan: LoanSummary | None
    assumptions: dict[str, float | str]
    notes: list[str]
