from enum import Enum

from pydantic import BaseModel, Field, model_validator

from app.schemas.bill import Phase


class PropertyType(str, Enum):
    house = "house"
    apartment = "apartment"
    small_business = "small_business"


class InputMode(str, Enum):
    monthly_bill = "monthly_bill"
    monthly_kwh = "monthly_kwh"
    appliances = "appliances"
    history = "history"


class ApplianceUsage(BaseModel):
    appliance_key: str = Field(max_length=64)
    quantity: int = Field(ge=0, le=500)
    hours_per_day: float = Field(ge=0, le=24, description="Hours on a typical day when the appliance is in use")
    power_w: int | None = Field(default=None, gt=0, le=100000)


class MonthlyReading(BaseModel):
    month: int = Field(ge=1, le=12)
    kwh: float | None = Field(default=None, gt=0, le=100000)
    bill_pkr: float | None = Field(default=None, gt=0, le=50_000_000)

    @model_validator(mode="after")
    def one_value(self) -> "MonthlyReading":
        if self.kwh is None and self.bill_pkr is None:
            raise ValueError("each reading needs kwh or bill_pkr")
        return self


class EnergyProfileInput(BaseModel):
    location_city: str | None = Field(default=None, max_length=80)
    latitude: float | None = None
    longitude: float | None = None
    property_type: PropertyType
    input_mode: InputMode
    monthly_bill_pkr: float | None = Field(default=None, gt=0, le=50_000_000)
    monthly_kwh: float | None = Field(default=None, gt=0, le=100000)
    reference_month: int | None = Field(
        default=None, ge=1, le=12, description="Month the bill or kWh is from. Empty = a typical month."
    )
    appliances: list[ApplianceUsage] = Field(default_factory=list, max_length=100)
    history: list[MonthlyReading] = Field(default_factory=list, max_length=12)

    # Connection details that change the bill
    disco: str | None = Field(default=None, max_length=10)
    is_protected: bool | None = None
    connection_phase: Phase = "single"
    is_tax_filer: bool = True

    @model_validator(mode="after")
    def validate_selected_input(self) -> "EnergyProfileInput":
        if not self.location_city and (self.latitude is None or self.longitude is None):
            raise ValueError("location_city or latitude and longitude is required")
        if self.input_mode == InputMode.monthly_bill and self.monthly_bill_pkr is None:
            raise ValueError("monthly_bill_pkr is required for monthly_bill mode")
        if self.input_mode == InputMode.monthly_kwh and self.monthly_kwh is None:
            raise ValueError("monthly_kwh is required for monthly_kwh mode")
        if self.input_mode == InputMode.appliances and not any(a.quantity > 0 for a in self.appliances):
            raise ValueError("at least one appliance with quantity above 0 is required for appliances mode")
        if self.input_mode == InputMode.history:
            if not self.history:
                raise ValueError("at least one monthly reading is required for history mode")
            if len({r.month for r in self.history}) != len(self.history):
                raise ValueError("each month can appear only once in history")
        return self

    @property
    def customer_type(self) -> str:
        return "commercial" if self.property_type == PropertyType.small_business else "residential"


# Kept as names used by the routes
EnergyProfilePreviewRequest = EnergyProfileInput


class EnergyProfilePreviewResponse(BaseModel):
    location_city: str
    property_type: PropertyType
    input_mode: InputMode
    data_readiness_score: int = Field(ge=0, le=100)
    factors: list[str]
    message: str
    accepted_appliances: int
