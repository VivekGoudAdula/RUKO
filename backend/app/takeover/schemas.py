"""RUKO Takeover — Typed schemas for authorization, state machine, dialogue, and events."""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class TakeoverState(str, Enum):
    UNAVAILABLE = "unavailable"
    AVAILABLE = "available"
    AUTHORIZATION_PENDING = "authorization_pending"
    AUTHORIZED = "authorized"
    PREPARING = "preparing"
    ACTIVE = "active"
    SPEAKING = "speaking"
    DISENGAGING = "disengaging"
    RESTORING = "restoring"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class TakeoverScope(str, Enum):
    SPEAK_ONLY = "speak_only"
    SPEAK_AND_END_CALL = "speak_and_end_call"


class DialogueIntent(str, Enum):
    ASSISTANT_DISCLOSURE = "assistant_disclosure"
    FINANCIAL_REQUEST_REFUSAL = "financial_request_refusal"
    CREDENTIAL_REQUEST_REFUSAL = "credential_request_refusal"
    AUTHORITY_CLAIM_RESPONSE = "authority_claim_response"
    SECRECY_REQUEST_REFUSAL = "secrecy_request_refusal"
    REMOTE_ACCESS_REFUSAL = "remote_access_refusal"
    INDEPENDENT_VERIFICATION = "independent_verification"
    CALL_TERMINATION_NOTICE = "call_termination_notice"
    UNKNOWN_REQUEST_RESPONSE = "unknown_request_response"


class TakeoverAuthorizeRequest(BaseModel):
    scope: TakeoverScope = TakeoverScope.SPEAK_ONLY
    locale: str = Field(default="en-IN", max_length=12)


class TakeoverClientEvent(BaseModel):
    type: Literal[
        "takeover.track_replaced",
        "takeover.track_replace_failed",
        "takeover.response_playing",
        "takeover.response_completed",
        "takeover.restored",
        "takeover.restore_failed",
        "takeover.cancel",
    ]
    takeover_id: str | None = None
    response_id: str | None = None
    reason: str | None = None


class TakeoverSessionSnapshot(BaseModel):
    takeover_id: str | None = None
    call_id: str
    protection_session_id: str
    session_generation: int
    scope: TakeoverScope | None = None
    state: TakeoverState
    locale: str = "en-IN"
    contextual_responses_used: int = 0
    max_contextual_responses: int = 2
    remaining_seconds: int = 0
    eligible: bool = False
    ineligible_reason: str | None = None
