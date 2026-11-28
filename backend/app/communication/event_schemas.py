"""RUKO Communication — Validated REST and WebSocket event schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.communication.call_state import CallStatus, ScreeningStatus


class CallCreateRequest(BaseModel):
    recipient_username: str = Field(min_length=3, max_length=32)
    caller_phone_number: str | None = Field(default=None, max_length=32)


class CallResponse(BaseModel):
    id: str
    caller_user_id: str
    caller_username: str
    caller_display_name: str
    recipient_user_id: str
    recipient_username: str
    recipient_display_name: str
    protection_session_id: str | None
    status: CallStatus
    screening_status: ScreeningStatus
    matched_contact_name: str | None
    matched_contact_relationship: str | None
    caller_phone_last_four: str | None
    caller_phone_unverified: bool = True
    protection_requested: bool
    created_at: datetime
    started_at: datetime | None = None
    ended_at: datetime | None = None


class CallListResponse(BaseModel):
    calls: list[CallResponse]


class IceServerConfig(BaseModel):
    urls: list[str]
    username: str | None = None
    credential: str | None = None


class IceConfigResponse(BaseModel):
    ice_servers: list[IceServerConfig]
    stun_only_notice: str


class WsEnvelope(BaseModel):
    type: str = Field(min_length=1, max_length=64)
    request_id: str | None = Field(default=None, max_length=64)
    call_id: str | None = Field(default=None, max_length=64)
    payload: dict[str, Any] = Field(default_factory=dict)


class CallAcceptPayload(BaseModel):
    protection_requested: bool = False


class CallProtectionTogglePayload(BaseModel):
    protection_requested: bool


class CallSdpPayload(BaseModel):
    type: str = Field(pattern="^(offer|answer)$")
    sdp: str = Field(min_length=1, max_length=32768)


class CallIceCandidatePayload(BaseModel):
    candidate: str = Field(max_length=4096)
    sdpMid: str | None = Field(default=None, max_length=128)
    sdpMLineIndex: int | None = Field(default=None, ge=0, le=32)
