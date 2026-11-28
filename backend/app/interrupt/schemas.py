"""RUKO Interrupt — Typed schemas for state machine, policy, and WebSocket events."""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class InterventionState(str, Enum):
    INACTIVE = "inactive"
    MONITORING = "monitoring"
    CAUTION = "caution"
    HIGH_RISK = "high_risk"
    INTERVENTION_PENDING = "intervention_pending"
    INTERVENTION_PLAYING = "intervention_playing"
    INTERVENTION_ACKNOWLEDGED = "intervention_acknowledged"
    SUPPORT_RECOMMENDED = "support_recommended"
    MONITORING_UNAVAILABLE = "monitoring_unavailable"
    STOPPED = "stopped"


class InterventionSeverity(str, Enum):
    INFO = "info"
    ELEVATED = "elevated"
    HIGH = "high"


class WarningMessage(BaseModel):
    message_id: str
    category: str
    severity: InterventionSeverity
    locale: str
    title: str
    instruction: str
    spoken_text: str
    audio_url: str | None = None


class InterventionRequest(BaseModel):
    intervention_id: str
    assessment_id: str
    protection_session_id: str
    call_id: str | None = None
    session_generation: int
    severity: InterventionSeverity
    message_id: str
    locale: str
    recommended_action: str
    priority: int = Field(ge=0, le=100)
    dedup_key: str
    title: str
    instruction: str
    spoken_text: str
    audio_url: str | None = None
    explanation_codes: list[str] = Field(default_factory=list)
    state: InterventionState = InterventionState.INTERVENTION_PENDING
    created_at_ms: int = 0


class InterventionClientEvent(BaseModel):
    """Client-reported playback/control events over /ws/audio or REST."""

    type: Literal[
        "intervention.playing",
        "intervention.completed",
        "intervention.acknowledged",
        "intervention.cancelled",
        "intervention.failed",
        "intervention.repeat",
        "intervention.toggle_spoken",
        "intervention.set_language",
    ]
    intervention_id: str | None = None
    enabled: bool | None = None
    locale: str | None = None
    reason: str | None = None


class InterventionSessionSnapshot(BaseModel):
    protection_session_id: str
    state: InterventionState
    session_generation: int
    spoken_warnings_enabled: bool = True
    preferred_warning_language: str = "en-IN"
    active_intervention: InterventionRequest | None = None
    support_recommended: bool = False
    playback_status: Literal["idle", "playing", "completed", "failed", "unavailable"] = "idle"
