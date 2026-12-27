from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    environment: str
    supabase: str = "not_configured"
    advisor_provider: str = "fallback"
    solar_model: str = "baseline"
