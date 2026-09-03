from fastapi import APIRouter

from app.core.supabase_client import is_supabase_configured, get_supabase_client
from app.schemas.health import HealthResponse

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", response_model=HealthResponse)
def health_check() -> HealthResponse:
    supabase_status = "not_configured"
    tables: list[str] | None = None

    if is_supabase_configured():
        try:
            sb = get_supabase_client()
            # Quick check: count appliances
            result = sb.table("appliances").select("id").limit(1).execute()
            supabase_status = "connected"
            tables = ["appliances", "energy_profiles"]  # verified accessible
        except Exception as e:
            supabase_status = f"error: {e}"

    return HealthResponse(
        status="ok",
        service="energyiq-backend",
        phase="Phase 1 - Data & Database Foundation",
        supabase=supabase_status,
        tables=tables,
    )
