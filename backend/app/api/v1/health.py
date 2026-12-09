from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.config import Settings
from app.dependencies.common import get_app_settings, get_health_service
from app.schemas.health import HealthResponse, LivenessResponse, ReadinessResponse
from app.services.health_service import HealthService

router = APIRouter(prefix="/health", tags=["Health"])


@router.get(
    "",
    response_model=HealthResponse,
    summary="Service Health Overview",
    description="Returns high-level application health metadata, active version, and environment.",
)
async def get_health(
    settings: Annotated[Settings, Depends(get_app_settings)],
    service: Annotated[HealthService, Depends(get_health_service)],
) -> HealthResponse:
    """Return top-level service health status."""
    return service.get_health_status(settings)


@router.get(
    "/live",
    response_model=LivenessResponse,
    summary="Liveness Probe",
    description="Indicates whether the application process is alive and responsive.",
)
async def get_liveness(
    service: Annotated[HealthService, Depends(get_health_service)],
) -> LivenessResponse:
    """Return process liveness probe state."""
    return service.get_liveness_status()


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="Readiness Probe",
    description="Indicates whether the application subsystem dependencies are ready to accept traffic.",
)
async def get_readiness(
    settings: Annotated[Settings, Depends(get_app_settings)],
    service: Annotated[HealthService, Depends(get_health_service)],
) -> ReadinessResponse:
    """Return subsystem traffic readiness state."""
    return await service.get_readiness_status(settings)
