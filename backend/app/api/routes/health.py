"""
RUKO Backend — Health endpoint.

Provides a lightweight liveness check that does not call external APIs,
download models, or expose sensitive runtime information.
"""

from __future__ import annotations

from fastapi import APIRouter

from app import SERVICE_NAME, VERSION
from app.core.config import settings
from app.schemas.system import HealthResponse
from app.utils.timestamps import utcnow

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Application health check",
    description=(
        "Returns the current health status of the RUKO backend. "
        "This endpoint does not perform any external calls."
    ),
    tags=["System"],
)
async def get_health() -> HealthResponse:
    """
    Return the health status of the running backend.

    This endpoint is intentionally lightweight:
      - No database queries.
      - No external API calls.
      - No model loading.
      - No sensitive information.
    """
    return HealthResponse(
        status="healthy",
        service=SERVICE_NAME,
        version=VERSION,
        mode=settings.ruko_mode.value,
        timestamp=utcnow(),
    )
