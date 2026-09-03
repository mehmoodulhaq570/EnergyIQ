from fastapi import APIRouter

from app.schemas.solar import SolarForecastRequest, SolarForecastResponse
from app.services.solar import forecast_solar_generation

router = APIRouter(prefix="/solar", tags=["solar"])


@router.post("/forecast", response_model=SolarForecastResponse)
def forecast(payload: SolarForecastRequest) -> SolarForecastResponse:
    return forecast_solar_generation(payload)
