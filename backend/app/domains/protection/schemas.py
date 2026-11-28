"""RUKO Protection — Schemas for protection sessions and participants."""

from __future__ import annotations

from datetime import datetime

from app.domains.identity.schemas import SUPPORTED_LOCALES
from app.domains.protection.state_machine import ProtectionSessionStatus
from pydantic import BaseModel, field_validator


class ProtectionSessionCreateRequest(BaseModel):
    preferred_locale: str = "en-IN"
    monitoring_requested: bool = False

    @field_validator("preferred_locale")
    @classmethod
    def validate_locale(cls, value: str) -> str:
        if value not in SUPPORTED_LOCALES:
            raise ValueError(f"Unsupported locale '{value}'.")
        return value


class ParticipantResponse(BaseModel):
    id: str
    user_id: str
    display_name: str
    participant_role: str
    joined_at: datetime
    left_at: datetime | None = None


class ProtectionSessionResponse(BaseModel):
    id: str
    owner_id: str
    owner_display_name: str
    status: ProtectionSessionStatus
    preferred_locale: str
    monitoring_requested: bool
    consent_snapshot: dict[str, bool]
    created_at: datetime
    started_at: datetime | None = None
    ended_at: datetime | None = None
    participants: list[ParticipantResponse] = []


class ProtectionSessionListResponse(BaseModel):
    sessions: list[ProtectionSessionResponse]
