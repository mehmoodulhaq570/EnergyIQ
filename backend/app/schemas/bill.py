from pydantic import BaseModel, Field


class BillEstimateRequest(BaseModel):
    monthly_kwh: float = Field(gt=0)
    customer_type: str = "residential"
    is_protected: bool | None = None
    include_placeholders: bool = True


class TariffLineItem(BaseModel):
    label: str
    amount_pkr: float


class BillEstimateResponse(BaseModel):
    customer_type: str
    monthly_kwh: float
    tariff_source: str
    tariff_source_url: str
    slab_label: str
    rate_pkr_per_kwh: float
    fixed_charge_pkr: float
    energy_charge_pkr: float
    subtotal_pkr: float
    estimated_bill_pkr: float
    forecast_plus_10_percent_pkr: float
    line_items: list[TariffLineItem]
    notes: list[str]
