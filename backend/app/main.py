from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.advisor import router as advisor_router
from app.api.analysis import router as analysis_router
from app.api.bills import router as bills_router
from app.api.catalog import router as catalog_router
from app.api.consumption import router as consumption_router
from app.api.energy_profiles import router as energy_profiles_router
from app.api.health import router as health_router
from app.api.me import router as me_router
from app.api.recommendations import router as recommendations_router
from app.api.solar import router as solar_router
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.core.middleware import ProtectionMiddleware

configure_logging()
settings = get_settings()
logger = get_logger("app")

app = FastAPI(
    title="EnergyIQ AI API",
    description="Energy consumption, Pakistan electricity bills, solar forecasts, solar recommendations and a grounded AI advisor.",
    version=settings.app_version,
    docs_url="/docs" if settings.environment != "production" else None,
    redoc_url=None,
)

app.add_middleware(ProtectionMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

for router in (
    health_router,
    catalog_router,
    energy_profiles_router,
    consumption_router,
    bills_router,
    solar_router,
    recommendations_router,
    analysis_router,
    advisor_router,
    me_router,
):
    app.include_router(router, prefix="/api/v1")


@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse({"detail": "Something went wrong. Please try again."}, status_code=500)


@app.get("/")
def root() -> dict[str, str]:
    return {"name": settings.app_name, "status": "running", "version": settings.app_version}
