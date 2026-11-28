"""RUKO Guardians — Schemas for pairing invites and guardian links."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from app.domains.guardians.permissions import GuardianPermission
from pydantic import BaseModel, Field


class InviteStatus(str, Enum):
    active = "active"
    claimed = "claimed"
    expired = "expired"
    revoked = "revoked"


class LinkStatus(str, Enum):
    pending = "pending"
    active = "active"
    rejected = "rejected"
    revoked = "revoked"
    expired = "expired"


class PairingInviteCreatedResponse(BaseModel):
    """Returned ONCE when an elder creates an invitation (code never stored in plaintext)."""

    invite_id: str
    code: str
    expires_at: datetime
    status: InviteStatus


class PairingInviteSummary(BaseModel):
    """Safe list representation (never exposes the pairing code)."""

    invite_id: str
    status: InviteStatus
    created_at: datetime
    expires_at: datetime
    claimed_at: datetime | None = None
    revoked_at: datetime | None = None


class PairingInviteListResponse(BaseModel):
    invites: list[PairingInviteSummary]


class PairingRedeemRequest(BaseModel):
    code: str = Field(min_length=4, max_length=24)


class ApproveLinkRequest(BaseModel):
    permissions: list[GuardianPermission] | None = None


class UpdatePermissionsRequest(BaseModel):
    permissions: list[GuardianPermission]


class GuardianLinkResponse(BaseModel):
    id: str
    elder_id: str
    elder_display_name: str
    elder_username: str
    guardian_id: str
    guardian_display_name: str
    guardian_username: str
    status: LinkStatus
    permissions: list[GuardianPermission]
    requested_at: datetime
    approved_at: datetime | None = None
    revoked_at: datetime | None = None


class GuardianLinkListResponse(BaseModel):
    links: list[GuardianLinkResponse]
