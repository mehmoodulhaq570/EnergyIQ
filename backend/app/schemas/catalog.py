from typing import Literal

from pydantic import BaseModel, Field

ClimateZone = Literal["hot_dry", "hot_humid", "composite", "cold"]


class Location(BaseModel):
    city: str
    province: str
    latitude: float
    longitude: float
    disco: str
    climate_zone: ClimateZone


class Disco(BaseModel):
    code: str
    name: str
    fpa_pkr_per_kwh: float


class Appliance(BaseModel):
    key: str
    name: str
    category: str
    default_power_w: int = Field(gt=0)
    typical_hours_per_day: float = Field(gt=0, le=24)
    duty_cycle: float = Field(gt=0, le=1)
    season_profile: str
    daytime_share: float = Field(ge=0, le=1)
    used_in: Literal["home", "business", "both"]


class ResolvedLocation(BaseModel):
    """A location the engines can use: a known city or a point snapped to the nearest one."""

    city: str
    province: str
    latitude: float
    longitude: float
    disco: str
    climate_zone: ClimateZone
    nearest_known_city: str
    distance_km: float
