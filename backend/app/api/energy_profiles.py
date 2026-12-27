from fastapi import APIRouter

from app.schemas.energy_profile import EnergyProfilePreviewRequest, EnergyProfilePreviewResponse
from app.services.catalog import resolve_location
from app.services.readiness import readiness_message, readiness_score

router = APIRouter(prefix="/energy-profiles", tags=["energy profiles"])


@router.post("/preview", response_model=EnergyProfilePreviewResponse)
def preview_energy_profile(payload: EnergyProfilePreviewRequest) -> EnergyProfilePreviewResponse:
    location = resolve_location(payload.location_city, payload.latitude, payload.longitude)
    score, factors = readiness_score(payload)
    return EnergyProfilePreviewResponse(
        location_city=location.city,
        property_type=payload.property_type,
        input_mode=payload.input_mode,
        data_readiness_score=score,
        factors=factors,
        message=readiness_message(score),
        accepted_appliances=len([a for a in payload.appliances if a.quantity > 0]),
    )
