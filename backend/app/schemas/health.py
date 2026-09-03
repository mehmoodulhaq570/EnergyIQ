from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str
    phase: str
    supabase: str = "not_configured"
    tables: list[str] | None = None
