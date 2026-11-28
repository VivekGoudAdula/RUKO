"""RUKO Consent — Schemas and supported consent scopes."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, field_validator

CURRENT_POLICY_VERSION = "prototype-v1"


class ConsentScope(str, Enum):
    """Explicit, revocable privacy and monitoring consent scopes."""

    protection_monitoring = "protection_monitoring"
    guardian_risk_alerts = "guardian_risk_alerts"
    guardian_incident_summary = "guardian_incident_summary"
    incident_evidence_retention = "incident_evidence_retention"


class ConsentUpdateRequest(BaseModel):
    """Update a single consent scope."""

    granted: bool
    policy_version: str = CURRENT_POLICY_VERSION

    @field_validator("policy_version")
    @classmethod
    def validate_policy_version(cls, value: str) -> str:
        if value != CURRENT_POLICY_VERSION:
            raise ValueError(
                f"Invalid policy_version '{value}'. Expected '{CURRENT_POLICY_VERSION}'."
            )
        return value


class EffectiveConsentItem(BaseModel):
    """Current effective consent state for a scope."""

    scope: ConsentScope
    granted: bool
    policy_version: str
    updated_at: datetime | None = None


class ConsentListResponse(BaseModel):
    """All effective consents for the authenticated user."""

    consents: list[EffectiveConsentItem]


class ConsentHistoryItem(BaseModel):
    """Single historical consent grant or revocation entry."""

    id: str
    scope: ConsentScope
    granted: bool
    policy_version: str
    created_at: datetime
    revoked_at: datetime | None = None


class ConsentHistoryResponse(BaseModel):
    """Auditable consent history for the authenticated user."""

    history: list[ConsentHistoryItem]
