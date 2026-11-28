"""RUKO Guardian — Typed schemas for alerts, deliveries, timeline, and safety checks."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

DeliveryState = Literal[
    "pending",
    "sent",
    "delivered",
    "acknowledged",
    "expired",
    "cancelled",
    "failed",
]

SafetyCheckState = Literal[
    "not_requested",
    "requested",
    "elder_responded_safe",
    "elder_responded_need_help",
    "elder_responded_unsure",
    "expired",
    "cancelled",
]

SafetyCheckResponseChoice = Literal["safe", "need_help", "unsure"]


class GuardianAlertResponse(BaseModel):
    alert_id: str
    protection_session_id: str
    call_id: str | None = None
    elder_id: str
    elder_display_name: str
    severity: str
    suspected_category: str
    signals: list[str] = Field(default_factory=list)
    explanation_codes: list[str] = Field(default_factory=list)
    summary: str
    recommended_action: str
    trigger_type: str
    created_at: datetime
    expires_at: datetime
    delivery_state: DeliveryState
    safety_check_state: SafetyCheckState = "not_requested"
    latest_safety_check_id: str | None = None
    identity_verified: bool = False


class TimelineEventResponse(BaseModel):
    id: str
    alert_id: str | None = None
    protection_session_id: str
    event_type: str
    summary_code: str
    detail_code: str | None = None
    created_at: datetime


class SafetyCheckResponse(BaseModel):
    check_id: str
    alert_id: str | None = None
    protection_session_id: str
    requesting_guardian_id: str
    requesting_guardian_name: str
    elder_id: str
    state: SafetyCheckState
    requested_at: datetime
    responded_at: datetime | None = None
    expires_at: datetime


class SafetyCheckRespondRequest(BaseModel):
    response: SafetyCheckResponseChoice


class FamilySupportRequestBody(BaseModel):
    confirm_one_time_share: bool = False


class FamilyStatusResponse(BaseModel):
    protection_session_id: str
    status: Literal[
        "no_authorized_guardian",
        "family_sharing_disabled",
        "alert_pending",
        "alert_sent",
        "alert_delivered",
        "alert_acknowledged",
        "safety_check_requested",
        "elder_responded_safe",
        "elder_responded_need_help",
        "elder_responded_unsure",
        "standby",
    ]
    latest_alert_id: str | None = None
    authorized_guardian_count: int = 0
    acknowledged_by_name: str | None = None
    active_safety_check: SafetyCheckResponse | None = None
    contact_requested_by_name: str | None = None
