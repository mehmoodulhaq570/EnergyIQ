from fastapi import APIRouter, Query

from app.schemas.catalog import Appliance, Disco, Location, ResolvedLocation
from app.services.catalog import get_appliances, get_discos, get_locations, resolve_location

router = APIRouter(tags=["catalog"])


@router.get("/locations", response_model=list[Location])
def list_locations() -> list[Location]:
    return get_locations()


@router.get("/locations/resolve", response_model=ResolvedLocation)
def resolve(
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
    city: str | None = Query(default=None, max_length=80),
) -> ResolvedLocation:
    """Snap any point in Pakistan to the nearest known city's data."""
    return resolve_location(city, latitude, longitude)


@router.get("/appliances", response_model=list[Appliance])
def list_appliances() -> list[Appliance]:
    return get_appliances()


@router.get("/discos", response_model=list[Disco])
def list_discos() -> list[Disco]:
    return get_discos()
