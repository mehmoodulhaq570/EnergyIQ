import math
from functools import lru_cache

from fastapi import HTTPException

from app.schemas.catalog import Appliance, Disco, Location, ResolvedLocation
from app.services.data_store import discos, load_json

# Pakistan bounding box, with a small margin.
_LAT_RANGE = (23.0, 37.5)
_LON_RANGE = (60.5, 77.5)


@lru_cache
def get_locations() -> list[Location]:
    return [Location(**item) for item in load_json("solar/pakistan_locations.json")]


@lru_cache
def get_appliances() -> list[Appliance]:
    return [Appliance(**item) for item in load_json("appliances/default_appliances.json")]


@lru_cache
def get_discos() -> list[Disco]:
    return [Disco(**item) for item in discos()["companies"]]


def appliance_map() -> dict[str, Appliance]:
    return {item.key: item for item in get_appliances()}


def get_disco(code: str) -> Disco:
    for disco in get_discos():
        if disco.code == code:
            return disco
    raise HTTPException(status_code=422, detail=f"Unknown electricity company: {code}")


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def resolve_location(
    city: str | None,
    latitude: float | None = None,
    longitude: float | None = None,
) -> ResolvedLocation:
    """Find a known city by name, or snap a latitude/longitude to the nearest known city."""
    locations = get_locations()

    if latitude is not None and longitude is not None:
        if not (_LAT_RANGE[0] <= latitude <= _LAT_RANGE[1] and _LON_RANGE[0] <= longitude <= _LON_RANGE[1]):
            raise HTTPException(status_code=422, detail="Coordinates must be inside Pakistan")
        nearest = min(locations, key=lambda loc: _haversine_km(latitude, longitude, loc.latitude, loc.longitude))
        return ResolvedLocation(
            city=city or f"{latitude:.3f}, {longitude:.3f}",
            province=nearest.province,
            latitude=latitude,
            longitude=longitude,
            disco=nearest.disco,
            climate_zone=nearest.climate_zone,
            nearest_known_city=nearest.city,
            distance_km=round(_haversine_km(latitude, longitude, nearest.latitude, nearest.longitude), 1),
        )

    if city:
        for loc in locations:
            if loc.city.lower() == city.strip().lower():
                return ResolvedLocation(**loc.model_dump(), nearest_known_city=loc.city, distance_km=0.0)

    raise HTTPException(
        status_code=422,
        detail="Unknown city. Pick a listed city or send latitude and longitude.",
    )
