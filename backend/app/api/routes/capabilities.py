"""
RUKO Backend — Capabilities endpoint.

Reports which RUKO capabilities are implemented, configured, available,
or planned. Future modules update the capability registry in
app/services/capability_service.py.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.schemas.system import CapabilitiesResponse
from app.services.capability_service import get_capabilities_response

router = APIRouter()


@router.get(
    "/capabilities",
    response_model=CapabilitiesResponse,
    summary="System capability report",
    description=(
        "Returns the current status of all RUKO capabilities. "
        "Only genuinely implemented capabilities are marked 'available'."
    ),
    tags=["System"],
)
async def get_capabilities() -> CapabilitiesResponse:
    """
    Return the current capability registry.

    The registry distinguishes between:
      - available:      Implemented and operational.
      - not_implemented: Planned for a future module.
      - not_configured: Present but missing required credentials.
      - unavailable:    Installed but non-functional.
    """
    return get_capabilities_response()
