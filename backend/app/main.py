from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.advisor import router as advisor_router
from app.api.bills import router as bills_router
from app.api.catalog import router as catalog_router
from app.api.consumption import router as consumption_router
from app.api.energy_profiles import router as energy_profiles_router
from app.api.health import router as health_router
from app.api.recommendations import router as recommendations_router
from app.api.solar import router as solar_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title="EnergyIQ AI API",
    description="FastAPI backend for EnergyIQ AI energy intelligence services.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api/v1")
app.include_router(catalog_router, prefix="/api/v1")
app.include_router(energy_profiles_router, prefix="/api/v1")
app.include_router(consumption_router, prefix="/api/v1")
app.include_router(bills_router, prefix="/api/v1")
app.include_router(solar_router, prefix="/api/v1")
app.include_router(recommendations_router, prefix="/api/v1")
app.include_router(advisor_router, prefix="/api/v1")


@app.get("/")
def root() -> dict[str, str]:
    return {
        "name": settings.app_name,
        "status": "running",
        "docs": "/docs",
    }
