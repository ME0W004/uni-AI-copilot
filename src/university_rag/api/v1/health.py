"""System health and operational readiness endpoints."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, status

from university_rag.core.config import Settings, get_settings
from university_rag.domain.schemas import HealthResponse

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Check system operational health",
    description=(
        "Returns service availability, version, and running environment "
        "without requiring external credentials."
    ),
)
async def check_health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return health status of the application."""
    return HealthResponse(
        status="healthy",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        timestamp=datetime.now(UTC),
    )
