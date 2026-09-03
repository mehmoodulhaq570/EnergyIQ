from fastapi import APIRouter

from app.schemas.catalog import Appliance, Location
from app.services.catalog import get_appliances, get_locations

router = APIRouter(tags=["catalog"])


@router.get("/locations", response_model=list[Location])
def list_locations() -> list[Location]:
    return get_locations()


@router.get("/appliances", response_model=list[Appliance])
def list_appliances() -> list[Appliance]:
    return get_appliances()
