"""RUKO Rescue — Typed schemas for incidents, redacted evidence, reports, and guidance."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

IncidentLifecycleState = Literal["draft", "review_required", "reviewed", "exported", "archived"]
YesNoUnknown = Literal["yes", "no", "unknown", "not_provided"]


class ReportingGuidanceResponse(BaseModel):
    helpline_number: str
    helpline_tel_uri: str
    portal_url: str
    immediate_steps: list[str]
    disclaimer: str


class IncidentCreateRequest(BaseModel):
    protection_session_id: str = Field(min_length=1, max_length=64)
    source_mode: Literal["webrtc", "speakerphone", "manual"] = "webrtc"


class IncidentEvidenceResponse(BaseModel):
    id: str
    incident_id: str
    source_event_id: str
    evidence_type: Literal["system_observation", "automated_inference", "user_reported"]
    redacted_content: str
    signal_category: str
    speaker_attribution: str
    recognition_uncertainty: str
    included: bool
    occurred_at: datetime


class EvidencePatchItem(BaseModel):
    evidence_id: str
    included: bool | None = None
    redacted_content: str | None = Field(default=None, max_length=1000)


class EvidencePatchRequest(BaseModel):
    updates: list[EvidencePatchItem] = Field(default_factory=list, max_length=50)


class IncidentReportResponse(BaseModel):
    id: str
    incident_id: str
    complainant_name: str
    contact_details: str
    location_city_state: str
    caller_claimed_identity: str
    caller_phone_manual: str
    user_description: str
    money_requested: YesNoUnknown
    money_transferred: YesNoUnknown
    confirmed_loss_amount: str
    transaction_reference: str
    official_ack_number: str
    additional_notes: str
    complaint_narrative: str
    report_version: int
    review_status: Literal["draft", "reviewed"]
    reviewed_at: datetime | None = None
    last_exported_at: datetime | None = None
    updated_at: datetime


class IncidentPatchRequest(BaseModel):
    complainant_name: str | None = Field(default=None, max_length=120)
    contact_details: str | None = Field(default=None, max_length=160)
    location_city_state: str | None = Field(default=None, max_length=120)
    caller_claimed_identity: str | None = Field(default=None, max_length=160)
    caller_phone_manual: str | None = Field(default=None, max_length=48)
    user_description: str | None = Field(default=None, max_length=4000)
    money_requested: YesNoUnknown | None = None
    money_transferred: YesNoUnknown | None = None
    confirmed_loss_amount: str | None = Field(default=None, max_length=64)
    transaction_reference: str | None = Field(default=None, max_length=120)
    official_ack_number: str | None = Field(default=None, max_length=120)
    additional_notes: str | None = Field(default=None, max_length=2000)
    complaint_narrative: str | None = Field(default=None, max_length=6000)


class ReportReviewRequest(BaseModel):
    confirmed: bool = True


class IncidentResponse(BaseModel):
    id: str
    elder_id: str
    protection_session_id: str
    call_id: str | None = None
    incident_category: str
    peak_risk_score: int
    peak_risk_level: str
    source_mode: str
    lifecycle_state: IncidentLifecycleState
    signal_codes: list[str]
    protective_actions: list[str]
    caller_identity_verified: bool
    started_at: datetime
    ended_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    report: IncidentReportResponse | None = None
