from typing import Literal

from pydantic import BaseModel, Field

CustomerType = Literal["residential", "commercial", "small_business"]
Phase = Literal["single", "three"]


class BillOptions(BaseModel):
    """Everything about a connection that changes the bill, apart from the units used."""

    customer_type: CustomerType = "residential"
    disco: str | None = Field(default=None, description="Electricity company code, e.g. LESCO or KE")
    location_city: str | None = Field(default=None, description="Used to pick the company when disco is empty")
    is_protected: bool | None = Field(
        default=None,
        description="True if the last 6 months were all 200 units or less. Empty = guess from units.",
    )
    is_lifeline: bool = False
    connection_phase: Phase = "single"
    is_tax_filer: bool = True
    include_taxes: bool = True


class BillEstimateRequest(BillOptions):
    monthly_kwh: float = Field(gt=0, le=100000)


class BillFromAmountRequest(BillOptions):
    bill_pkr: float = Field(gt=0, le=50_000_000)


class TariffLineItem(BaseModel):
    key: str
    label: str
    amount_pkr: float
    status: Literal["official", "assumed"]


class SlabWarning(BaseModel):
    units_to_next_slab: int
    next_slab_label: str
    extra_cost_pkr: float = Field(description="How much more the bill would be one unit into the next slab")


class BillEstimateResponse(BaseModel):
    customer_type: Literal["residential", "commercial"]
    disco: str
    disco_name: str
    monthly_kwh: float
    billable_units: int
    category: str
    slab_label: str
    rate_pkr_per_kwh: float
    energy_charge_pkr: float
    fixed_charge_pkr: float
    subtotal_pkr: float = Field(description="Base tariff only: energy + fixed charge")
    other_charges_pkr: float = Field(description="Adjustments, duty, taxes and fees")
    estimated_bill_pkr: float
    effective_rate_pkr_per_kwh: float
    forecast_plus_10_percent_pkr: float
    line_items: list[TariffLineItem]
    slab_warning: SlabWarning | None = None
    tariff_source: str
    tariff_source_url: str
    notes: list[str]


class BillFromAmountResponse(BaseModel):
    bill_pkr: float
    estimated_kwh: float
    effective_rate_pkr_per_kwh: float
    exact_match: bool = Field(
        description="False when the amount falls in a jump between two slabs; the closest lower usage is returned"
    )
    bill_at_estimate_pkr: float
