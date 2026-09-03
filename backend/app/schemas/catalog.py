from pydantic import BaseModel, Field


class Location(BaseModel):
    city: str
    province: str
    latitude: float
    longitude: float


class Appliance(BaseModel):
    key: str
    name: str
    default_power_w: int = Field(gt=0)
    typical_hours_per_day: float = Field(gt=0, le=24)
    efficiency_factor: float = Field(gt=0, le=1)
