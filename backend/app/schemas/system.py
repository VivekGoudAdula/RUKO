"""
RUKO Backend — Pydantic schemas for system (health, capabilities) endpoints.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class CapabilityStatus(str, Enum):
    """
    Machine-readable status values for capability reporting.

    - available:        The capability is implemented and operational.
    - disabled:         Implemented for a future phase and currently disabled by configuration.
    - unavailable:      Installed but non-functional (e.g., missing config).
    - not_configured:   The integration exists but lacks required credentials.
    - not_implemented:  Planned for a future module; not yet built.
    - initializing:     Actively loading during startup.
    - degraded:         Partially functional; some operations may fail.
    """

    available = "available"
    disabled = "disabled"
    unavailable = "unavailable"
    not_configured = "not_configured"
    not_implemented = "not_implemented"
    initializing = "initializing"
    degraded = "degraded"


class CapabilityInfo(BaseModel):
    """
    Describes a single system capability.

    Args:
        id:       Stable machine-readable identifier. Never rename.
        name:     Human-readable display name.
        status:   Current operational status.
        required: Whether unavailability blocks core startup.
        reason:   Explanation when status is not 'available'. None when available.
    """

    id: str
    name: str
    status: CapabilityStatus
    required: bool
    reason: str | None = None


class HealthResponse(BaseModel):
    """Response schema for GET /api/health."""

    status: str
    service: str
    version: str
    mode: str
    timestamp: datetime


class CapabilitiesResponse(BaseModel):
    """Response schema for GET /api/capabilities."""

    version: str
    mode: str
    product_phase: int = 2
    features: dict[str, bool | int] = {}
    capabilities: list[CapabilityInfo]
