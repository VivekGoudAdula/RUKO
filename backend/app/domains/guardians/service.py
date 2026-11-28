"""RUKO Guardians — Two-stage pairing, approval, permissions, and revocation."""

from __future__ import annotations

from datetime import timedelta

from app.core.config import settings
from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    ErrorCode,
    ForbiddenError,
    NotFoundError,
)
from app.database.models.guardian_link import GuardianLink
from app.database.models.pairing_invite import PairingInvite
from app.database.models.user import User
from app.domains.audit.service import record_audit_event
from app.domains.guardians.permissions import (
    DEFAULT_GUARDIAN_PERMISSIONS,
    GuardianPermission,
    normalize_permissions,
)
from app.domains.guardians.schemas import (
    GuardianLinkResponse,
    InviteStatus,
    LinkStatus,
    PairingInviteCreatedResponse,
    PairingInviteSummary,
)
from app.security.installation_keys import hmac_pairing_code
from app.security.tokens import generate_pairing_code, normalize_pairing_code
from app.utils.timestamps import utcnow
from sqlalchemy import update
from sqlalchemy.orm import Session


def _map_link(db: Session, link: GuardianLink) -> GuardianLinkResponse:
    elder = db.query(User).filter(User.id == link.elder_id).one()
    guardian = db.query(User).filter(User.id == link.guardian_id).one()
    return GuardianLinkResponse(
        id=link.id,
        elder_id=link.elder_id,
        elder_display_name=elder.display_name,
        elder_username=elder.username,
        guardian_id=link.guardian_id,
        guardian_display_name=guardian.display_name,
        guardian_username=guardian.username,
        status=LinkStatus(link.status),
        permissions=[GuardianPermission(p) for p in link.permissions],
        requested_at=link.requested_at,
        approved_at=link.approved_at,
        revoked_at=link.revoked_at,
    )


def create_pairing_invite(
    db: Session,
    *,
    elder: User,
    request_id: str | None = None,
) -> PairingInviteCreatedResponse:
    """Create a short-lived, single-use pairing invite for `elder`."""
    raw_code = generate_pairing_code()
    normalized = normalize_pairing_code(raw_code)
    digest = hmac_pairing_code(normalized)
    now = utcnow()
    expires_at = now + timedelta(minutes=settings.ruko_pairing_code_ttl_minutes)

    invite = PairingInvite(
        elder_id=elder.id,
        code_hash=digest,
        status=InviteStatus.active.value,
        created_at=now,
        expires_at=expires_at,
    )
    db.add(invite)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=elder.id,
        event_type="pairing_invite_created",
        resource_type="pairing_invite",
        resource_id=invite.id,
        request_id=request_id,
    )
    db.commit()

    return PairingInviteCreatedResponse(
        invite_id=invite.id,
        code=raw_code,
        expires_at=expires_at,
        status=InviteStatus.active,
    )


def list_pairing_invites(db: Session, elder_id: str) -> list[PairingInviteSummary]:
    """List pairing invites for `elder_id` without ever exposing plaintext codes."""
    now = utcnow()
    rows = (
        db.query(PairingInvite)
        .filter(PairingInvite.elder_id == elder_id)
        .order_by(PairingInvite.created_at.desc())
        .limit(50)
        .all()
    )
    result: list[PairingInviteSummary] = []
    for row in rows:
        effective_status = row.status
        if effective_status == InviteStatus.active.value and row.expires_at <= now:
            effective_status = InviteStatus.expired.value
        result.append(
            PairingInviteSummary(
                invite_id=row.id,
                status=InviteStatus(effective_status),
                created_at=row.created_at,
                expires_at=row.expires_at,
                claimed_at=row.claimed_at,
                revoked_at=row.revoked_at,
            )
        )
    return result


def revoke_pairing_invite(
    db: Session,
    *,
    elder_id: str,
    invite_id: str,
) -> None:
    """Revoke an active pairing invite owned by `elder_id`."""
    invite = (
        db.query(PairingInvite)
        .filter(
            PairingInvite.id == invite_id,
            PairingInvite.elder_id == elder_id,
        )
        .one_or_none()
    )
    if invite is None:
        raise NotFoundError("Pairing invitation not found.")
    if invite.status == InviteStatus.active.value:
        invite.status = InviteStatus.revoked.value
        invite.revoked_at = utcnow()
        db.commit()


def redeem_pairing_code(
    db: Session,
    *,
    guardian: User,
    raw_code: str,
    request_id: str | None = None,
) -> GuardianLinkResponse:
    """
    Atomically claim a valid pairing invitation and create a PENDING guardian link.

    A pending link grants zero active access until approved by the elder.
    """
    normalized = normalize_pairing_code(raw_code)
    if len(normalized) != 8:
        raise BadRequestError("Invalid pairing code format.")

    digest = hmac_pairing_code(normalized)
    invite = db.query(PairingInvite).filter(PairingInvite.code_hash == digest).one_or_none()
    if invite is None:
        raise BadRequestError("The pairing code is invalid.")

    if invite.elder_id == guardian.id:
        raise ForbiddenError(message="You cannot pair with your own account.")

    now = utcnow()
    if invite.status == InviteStatus.revoked.value:
        raise ConflictError(
            code=ErrorCode.PAIRING_CODE_REVOKED,
            message="This pairing code has been revoked.",
        )
    if invite.status == InviteStatus.claimed.value:
        raise ConflictError(
            code=ErrorCode.PAIRING_CODE_INVALID,
            message="This pairing code has already been used.",
        )
    if invite.status == InviteStatus.expired.value or invite.expires_at <= now:
        invite.status = InviteStatus.expired.value
        db.commit()
        raise ConflictError(
            code=ErrorCode.PAIRING_CODE_EXPIRED,
            message="This pairing code has expired.",
        )

    existing_link = (
        db.query(GuardianLink)
        .filter(
            GuardianLink.elder_id == invite.elder_id,
            GuardianLink.guardian_id == guardian.id,
            GuardianLink.status.in_([LinkStatus.pending.value, LinkStatus.active.value]),
        )
        .one_or_none()
    )
    if existing_link is not None:
        raise ConflictError(
            code=ErrorCode.BAD_REQUEST,
            message="A pending or active relationship already exists for this account.",
        )

    # Atomic single-use claim prevents concurrent redemption races.
    stmt = (
        update(PairingInvite)
        .where(
            PairingInvite.id == invite.id,
            PairingInvite.status == InviteStatus.active.value,
            PairingInvite.expires_at > now,
        )
        .values(
            status=InviteStatus.claimed.value,
            claimed_by_user_id=guardian.id,
            claimed_at=now,
        )
    )
    result = db.execute(stmt)
    if result.rowcount != 1:
        db.rollback()
        raise ConflictError(
            code=ErrorCode.PAIRING_CODE_INVALID,
            message="This pairing code is no longer available.",
        )

    link = GuardianLink(
        elder_id=invite.elder_id,
        guardian_id=guardian.id,
        status=LinkStatus.pending.value,
        permissions=[],
        requested_at=now,
    )
    db.add(link)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=guardian.id,
        event_type="pairing_invite_claimed",
        resource_type="guardian_link",
        resource_id=link.id,
        request_id=request_id,
    )
    db.commit()
    db.refresh(link)
    return _map_link(db, link)


def list_guardian_links(db: Session, user: User) -> list[GuardianLinkResponse]:
    """List relationships where `user` is either the elder or the guardian."""
    query = db.query(GuardianLink)
    if user.role == "elder":
        query = query.filter(GuardianLink.elder_id == user.id)
    else:
        query = query.filter(GuardianLink.guardian_id == user.id)
    rows = query.order_by(GuardianLink.requested_at.desc()).limit(100).all()
    return [_map_link(db, row) for row in rows]


def get_guardian_link_for_user(db: Session, user: User, link_id: str) -> GuardianLinkResponse:
    """Retrieve a single relationship if `user` is a participant."""
    link = _get_link_or_404(db, link_id)
    if link.elder_id != user.id and link.guardian_id != user.id:
        raise NotFoundError("Guardian relationship not found.")
    return _map_link(db, link)


def _get_link_or_404(db: Session, link_id: str) -> GuardianLink:
    link = db.query(GuardianLink).filter(GuardianLink.id == link_id).one_or_none()
    if link is None:
        raise NotFoundError("Guardian relationship not found.")
    return link


def approve_guardian_link(
    db: Session,
    *,
    elder: User,
    link_id: str,
    permissions: list[GuardianPermission] | None,
    request_id: str | None = None,
) -> GuardianLinkResponse:
    """Approve a pending guardian link (elder owner only)."""
    link = _get_link_or_404(db, link_id)
    if link.elder_id != elder.id:
        raise ForbiddenError(message="Only the elder can approve this request.")
    if link.status != LinkStatus.pending.value:
        raise ConflictError(
            code=ErrorCode.GUARDIAN_LINK_NOT_ACTIVE,
            message="Only pending guardian requests can be approved.",
        )

    chosen = DEFAULT_GUARDIAN_PERMISSIONS if permissions is None else permissions
    now = utcnow()
    link.status = LinkStatus.active.value
    link.permissions = normalize_permissions(chosen)
    link.approved_at = now

    record_audit_event(
        db,
        actor_user_id=elder.id,
        event_type="guardian_link_approved",
        resource_type="guardian_link",
        resource_id=link.id,
        request_id=request_id,
        safe_metadata={"permissions": link.permissions},
    )
    db.commit()
    db.refresh(link)
    return _map_link(db, link)


def reject_guardian_link(
    db: Session,
    *,
    elder: User,
    link_id: str,
) -> GuardianLinkResponse:
    """Reject a pending guardian link (elder owner only)."""
    link = _get_link_or_404(db, link_id)
    if link.elder_id != elder.id:
        raise ForbiddenError(message="Only the elder can reject this request.")
    if link.status != LinkStatus.pending.value:
        raise ConflictError(
            code=ErrorCode.BAD_REQUEST,
            message="Only pending guardian requests can be rejected.",
        )
    link.status = LinkStatus.rejected.value
    link.revoked_at = utcnow()
    db.commit()
    db.refresh(link)
    return _map_link(db, link)


def update_guardian_permissions(
    db: Session,
    *,
    elder: User,
    link_id: str,
    permissions: list[GuardianPermission],
    request_id: str | None = None,
) -> GuardianLinkResponse:
    """Update permission scopes on an active guardian link (elder only)."""
    link = _get_link_or_404(db, link_id)
    if link.elder_id != elder.id:
        raise ForbiddenError(message="Only the elder can modify guardian permissions.")
    if link.status != LinkStatus.active.value:
        raise ConflictError(
            code=ErrorCode.GUARDIAN_LINK_NOT_ACTIVE,
            message="Permissions can only be updated on active relationships.",
        )

    link.permissions = normalize_permissions(permissions)
    record_audit_event(
        db,
        actor_user_id=elder.id,
        event_type="permissions_updated",
        resource_type="guardian_link",
        resource_id=link.id,
        request_id=request_id,
        safe_metadata={"permissions": link.permissions},
    )
    db.commit()
    db.refresh(link)
    return _map_link(db, link)


def revoke_guardian_link(
    db: Session,
    *,
    user: User,
    link_id: str,
    request_id: str | None = None,
) -> None:
    """Revoke/disconnect a guardian link (allowed for either elder or guardian participant)."""
    link = _get_link_or_404(db, link_id)
    if link.elder_id != user.id and link.guardian_id != user.id:
        raise NotFoundError("Guardian relationship not found.")

    if link.status != LinkStatus.revoked.value:
        link.status = LinkStatus.revoked.value
        link.revoked_at = utcnow()
        record_audit_event(
            db,
            actor_user_id=user.id,
            event_type="guardian_link_revoked",
            resource_type="guardian_link",
            resource_id=link.id,
            request_id=request_id,
        )
        db.commit()


def get_active_link_with_permission(
    db: Session,
    *,
    elder_id: str,
    guardian_id: str,
    permission: GuardianPermission,
) -> GuardianLink | None:
    """Return active link if `guardian_id` holds `permission` for `elder_id`."""
    link = (
        db.query(GuardianLink)
        .filter(
            GuardianLink.elder_id == elder_id,
            GuardianLink.guardian_id == guardian_id,
            GuardianLink.status == LinkStatus.active.value,
        )
        .one_or_none()
    )
    if link is None or permission.value not in link.permissions:
        return None
    return link
