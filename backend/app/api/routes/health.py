"""Health-check API routes."""

from datetime import UTC, datetime

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.database.session import check_database_connection
from app.schemas.health import DatabaseHealthResponse, HealthResponse

router = APIRouter(prefix="/health", tags=["Health"])


@router.get(
    "",
    response_model=HealthResponse,
    summary="Application health check",
    description="Returns the API liveness status, version, and active environment.",
)
async def health_check() -> HealthResponse:
    """Return basic service liveness information."""
    return HealthResponse(
        status="ok",
        app=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        timestamp=datetime.now(UTC),
    )


@router.get(
    "/db",
    response_model=DatabaseHealthResponse,
    summary="Database connectivity check",
    description="Verifies that the backend can connect to the configured PostgreSQL database.",
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": DatabaseHealthResponse,
            "description": "Database is currently unreachable.",
        }
    },
)
async def database_health_check() -> DatabaseHealthResponse | JSONResponse:
    """Execute a lightweight database connectivity check (`SELECT 1`)."""
    connected, message = check_database_connection()
    payload = DatabaseHealthResponse(
        status="connected" if connected else "disconnected",
        message=message,
        timestamp=datetime.now(UTC),
    )
    if not connected:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(mode="json"),
        )
    return payload
