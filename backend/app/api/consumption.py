from fastapi import APIRouter

from app.schemas.consumption import ConsumptionEstimateRequest, ConsumptionEstimateResponse
from app.services.consumption import estimate_consumption

router = APIRouter(prefix="/consumption", tags=["consumption"])


@router.post("/estimate", response_model=ConsumptionEstimateResponse)
def estimate(payload: ConsumptionEstimateRequest) -> ConsumptionEstimateResponse:
    return estimate_consumption(payload)
