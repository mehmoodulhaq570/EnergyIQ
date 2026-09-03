from fastapi import APIRouter

from app.schemas.recommendation import (
    SolarRecommendationRequest,
    SolarRecommendationResponse,
)
from app.services.recommendation import recommend_solar_system

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.post("/solar", response_model=SolarRecommendationResponse)
def recommend_solar(payload: SolarRecommendationRequest) -> SolarRecommendationResponse:
    return recommend_solar_system(payload)
