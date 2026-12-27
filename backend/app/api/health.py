from fastapi import APIRouter

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.supabase_client import get_supabase_client, is_supabase_configured
from app.schemas.health import HealthResponse

router = APIRouter(prefix="/health", tags=["health"])
logger = get_logger("health")


@router.get("", response_model=HealthResponse)
def health_check() -> HealthResponse:
    from app.services.advisor import active_provider_name
    from app.services.solar_model import model_info

    settings = get_settings()
    supabase_status = "not_configured"

    if is_supabase_configured():
        try:
            get_supabase_client().table("appliances").select("id").limit(1).execute()
            supabase_status = "connected"
        except Exception:
            logger.exception("Supabase health check failed")
            supabase_status = "error"

    return HealthResponse(
        status="ok",
        service="energyiq-backend",
        version=settings.app_version,
        environment=settings.environment,
        supabase=supabase_status,
        advisor_provider=active_provider_name(),
        solar_model=model_info().get("version", "baseline"),
    )
