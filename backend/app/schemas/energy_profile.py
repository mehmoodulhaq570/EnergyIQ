from enum import Enum
from pydantic import BaseModel, Field, model_validator


class PropertyType(str, Enum):
    house = "house"
    apartment = "apartment"
    small_business = "small_business"


class InputMode(str, Enum):
    monthly_bill = "monthly_bill"
    monthly_kwh = "monthly_kwh"
    appliances = "appliances"


class ApplianceUsage(BaseModel):
    appliance_key: str
    quantity: int = Field(ge=0)
    hours_per_day: float = Field(ge=0, le=24)
    power_w: int | None = Field(default=None, gt=0)


class EnergyProfilePreviewRequest(BaseModel):
    location_city: str
    property_type: PropertyType
    input_mode: InputMode
    monthly_bill_pkr: float | None = Field(default=None, gt=0)
    monthly_kwh: float | None = Field(default=None, gt=0)
    appliances: list[ApplianceUsage] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_selected_input(self) -> "EnergyProfilePreviewRequest":
        if self.input_mode == InputMode.monthly_bill and self.monthly_bill_pkr is None:
            raise ValueError("monthly_bill_pkr is required for monthly_bill mode")
        if self.input_mode == InputMode.monthly_kwh and self.monthly_kwh is None:
            raise ValueError("monthly_kwh is required for monthly_kwh mode")
        if self.input_mode == InputMode.appliances and not self.appliances:
            raise ValueError("at least one appliance is required for appliances mode")
        return self


class EnergyProfilePreviewResponse(BaseModel):
    location_city: str
    property_type: PropertyType
    input_mode: InputMode
    data_readiness_score: int = Field(ge=0, le=100)
    next_engine: str
    message: str
    accepted_appliances: int
