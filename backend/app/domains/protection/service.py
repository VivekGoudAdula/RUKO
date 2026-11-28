"""RUKO Protection — Protection session and participant authorization service."""

from __future__ import annotations

from app.core.exceptions import ErrorCode, ForbiddenError, NotFoundError
from app.database.models.guardian_link import GuardianLink
from app.database.models.protection_participant import ProtectionParticipant
from app.database.models.protection_session import ProtectionSession
from app.database.models.user import User
from app.domains.audit.service import record_audit_event
from app.domains.consent.schemas import ConsentScope
from app.domains.consent.service import get_consent_snapshot, is_consent_granted
from app.domains.guardians.permissions import GuardianPermission
from app.domains.guardians.schemas import LinkStatus
from app.domains.guardians.service import get_active_link_with_permission
from app.domains.protection.schemas import (
    ParticipantResponse,
    ProtectionSessionCreateRequest,
    ProtectionSessionResponse,
)
from app.domains.protection.state_machine import (
    ProtectionSessionStatus,
    validate_transition,
)
from app.utils.timestamps import utcnow
from sqlalchemy.orm import Session


def _map_session(db: Session, session: ProtectionSession) -> ProtectionSessionResponse:
    owner = db.query(User).filter(User.id == session.owner_id).one()
    participants_rows = (
        db.query(ProtectionParticipant)
        .filter(ProtectionParticipant.session_id == session.id)
        .order_by(ProtectionParticipant.joined_at.asc())
        .all()
    )
    participants: list[ParticipantResponse] = []
    for p in participants_rows:
        p_user = db.query(User).filter(User.id == p.user_id).one()
        participants.append(
            ParticipantResponse(
                id=p.id,
                user_id=p.user_id,
                display_name=p_user.display_name,
                participant_role=p.participant_role,
                joined_at=p.joined_at,
                left_at=p.left_at,
            )
        )
    return ProtectionSessionResponse(
        id=session.id,
        owner_id=session.owner_id,
        owner_display_name=owner.display_name,
        status=ProtectionSessionStatus(session.status),
        preferred_locale=session.preferred_locale,
        monitoring_requested=session.monitoring_requested,
        consent_snapshot=session.consent_snapshot,
        created_at=session.created_at,
        started_at=session.started_at,
        ended_at=session.ended_at,
        participants=participants,
    )


def _guardian_can_access_session(
    db: Session,
    *,
    guardian_id: str,
    owner_id: str,
) -> bool:
    """
    Verify active guardian link, `view_session_status` permission,
    and current elder consent (`guardian_risk_alerts`).
    """
    link = get_active_link_with_permission(
        db,
        elder_id=owner_id,
        guardian_id=guardian_id,
        permission=GuardianPermission.view_session_status,
    )
    if link is None:
        return False
    return is_consent_granted(db, owner_id, ConsentScope.guardian_risk_alerts)


def _get_session_or_404(db: Session, session_id: str) -> ProtectionSession:
    session = db.query(ProtectionSession).filter(ProtectionSession.id == session_id).one_or_none()
    if session is None:
        raise NotFoundError("Protection session not found.")
    return session


def _require_owner(session: ProtectionSession, user: User) -> None:
    if session.owner_id != user.id:
        raise ForbiddenError(message="Only the session owner can perform this action.")


def create_protection_session(
    db: Session,
    *,
    elder: User,
    payload: ProtectionSessionCreateRequest,
    request_id: str | None = None,
) -> ProtectionSessionResponse:
    """Create a new isolated protection session owned by `elder`."""
    snapshot = get_consent_snapshot(db, elder.id)
    now = utcnow()
    session = ProtectionSession(
        owner_id=elder.id,
        status=ProtectionSessionStatus.created.value,
        preferred_locale=payload.preferred_locale,
        monitoring_requested=payload.monitoring_requested,
        consent_snapshot=snapshot,
        created_at=now,
    )
    db.add(session)
    db.flush()

    owner_participant = ProtectionParticipant(
        session_id=session.id,
        user_id=elder.id,
        participant_role="elder_owner",
        joined_at=now,
    )
    db.add(owner_participant)

    record_audit_event(
        db,
        actor_user_id=elder.id,
        event_type="protection_session_created",
        resource_type="protection_session",
        resource_id=session.id,
        request_id=request_id,
    )
    db.commit()
    db.refresh(session)
    return _map_session(db, session)


def list_protection_sessions(
    db: Session, user: User, limit: int = 50
) -> list[ProtectionSessionResponse]:
    """List only sessions `user` is currently authorized to view."""
    if user.role == "elder":
        rows = (
            db.query(ProtectionSession)
            .filter(ProtectionSession.owner_id == user.id)
            .order_by(ProtectionSession.created_at.desc())
            .limit(limit)
            .all()
        )
        return [_map_session(db, row) for row in rows]

    # Guardian: only sessions belonging to actively linked elders with permission + consent.
    active_links = (
        db.query(GuardianLink)
        .filter(
            GuardianLink.guardian_id == user.id,
            GuardianLink.status == LinkStatus.active.value,
        )
        .all()
    )
    authorized_elder_ids = [
        link.elder_id
        for link in active_links
        if GuardianPermission.view_session_status.value in link.permissions
        and is_consent_granted(db, link.elder_id, ConsentScope.guardian_risk_alerts)
    ]
    if not authorized_elder_ids:
        return []

    rows = (
        db.query(ProtectionSession)
        .filter(ProtectionSession.owner_id.in_(authorized_elder_ids))
        .order_by(ProtectionSession.created_at.desc())
        .limit(limit)
        .all()
    )
    return [_map_session(db, row) for row in rows]


def get_protection_session(db: Session, user: User, session_id: str) -> ProtectionSessionResponse:
    """Return a session only if `user` is the owner or an authorized guardian."""
    session = _get_session_or_404(db, session_id)
    if session.owner_id == user.id:
        return _map_session(db, session)
    if user.role == "guardian" and _guardian_can_access_session(
        db, guardian_id=user.id, owner_id=session.owner_id
    ):
        return _map_session(db, session)
    # Do not leak existence of inaccessible sessions.
    raise NotFoundError("Protection session not found.")


def mark_session_ready(
    db: Session,
    *,
    elder: User,
    session_id: str,
) -> ProtectionSessionResponse:
    """Transition `created -> ready` after verifying current monitoring consent."""
    session = _get_session_or_404(db, session_id)
    _require_owner(session, elder)
    validate_transition(ProtectionSessionStatus(session.status), ProtectionSessionStatus.ready)

    if not is_consent_granted(db, elder.id, ConsentScope.protection_monitoring):
        raise ForbiddenError(
            code=ErrorCode.CONSENT_REQUIRED,
            message="Protection monitoring consent must be granted before marking the session ready.",
        )

    session.status = ProtectionSessionStatus.ready.value
    session.consent_snapshot = get_consent_snapshot(db, elder.id)
    session.started_at = utcnow()
    db.commit()
    db.refresh(session)
    return _map_session(db, session)


def join_protection_session(
    db: Session,
    *,
    user: User,
    session_id: str,
) -> ProtectionSessionResponse:
    """Allow an authorized guardian (or owner) to join a non-terminal session."""
    session = _get_session_or_404(db, session_id)
    if session.status in (
        ProtectionSessionStatus.ended.value,
        ProtectionSessionStatus.cancelled.value,
    ):
        raise ForbiddenError(
            code=ErrorCode.INVALID_SESSION_TRANSITION,
            message="Cannot join an ended or cancelled protection session.",
        )

    is_owner = session.owner_id == user.id
    is_authorized_guardian = user.role == "guardian" and _guardian_can_access_session(
        db, guardian_id=user.id, owner_id=session.owner_id
    )
    if not (is_owner or is_authorized_guardian):
        raise ForbiddenError(
            code=ErrorCode.PERMISSION_REQUIRED,
            message="You are not authorized to join this protection session.",
        )

    active_participant = (
        db.query(ProtectionParticipant)
        .filter(
            ProtectionParticipant.session_id == session.id,
            ProtectionParticipant.user_id == user.id,
            ProtectionParticipant.left_at.is_(None),
        )
        .one_or_none()
    )
    if active_participant is None:
        db.add(
            ProtectionParticipant(
                session_id=session.id,
                user_id=user.id,
                participant_role="elder_owner" if is_owner else "guardian_support",
                joined_at=utcnow(),
            )
        )
        db.commit()
    return _map_session(db, session)


def leave_protection_session(
    db: Session,
    *,
    user: User,
    session_id: str,
) -> ProtectionSessionResponse:
    """Mark an active participant as having left the session."""
    session = _get_session_or_404(db, session_id)
    participant = (
        db.query(ProtectionParticipant)
        .filter(
            ProtectionParticipant.session_id == session.id,
            ProtectionParticipant.user_id == user.id,
            ProtectionParticipant.left_at.is_(None),
        )
        .one_or_none()
    )
    if participant is None:
        raise NotFoundError("Active session participation not found.")

    participant.left_at = utcnow()
    db.commit()
    return _map_session(db, session)


def _close_session(
    db: Session,
    *,
    elder: User,
    session_id: str,
    target_status: ProtectionSessionStatus,
    request_id: str | None = None,
) -> ProtectionSessionResponse:
    session = _get_session_or_404(db, session_id)
    _require_owner(session, elder)
    validate_transition(ProtectionSessionStatus(session.status), target_status)

    now = utcnow()
    session.status = target_status.value
    session.ended_at = now

    active_participants = (
        db.query(ProtectionParticipant)
        .filter(
            ProtectionParticipant.session_id == session.id,
            ProtectionParticipant.left_at.is_(None),
        )
        .all()
    )
    for participant in active_participants:
        participant.left_at = now

    record_audit_event(
        db,
        actor_user_id=elder.id,
        event_type="protection_session_ended",
        resource_type="protection_session",
        resource_id=session.id,
        request_id=request_id,
        safe_metadata={"status": target_status.value},
    )
    db.commit()
    db.refresh(session)
    return _map_session(db, session)


def end_protection_session(
    db: Session,
    *,
    elder: User,
    session_id: str,
    request_id: str | None = None,
) -> ProtectionSessionResponse:
    """End an active/created protection session (owner only)."""
    return _close_session(
        db,
        elder=elder,
        session_id=session_id,
        target_status=ProtectionSessionStatus.ended,
        request_id=request_id,
    )


def cancel_protection_session(
    db: Session,
    *,
    elder: User,
    session_id: str,
    request_id: str | None = None,
) -> ProtectionSessionResponse:
    """Cancel a protection session (owner only)."""
    return _close_session(
        db,
        elder=elder,
        session_id=session_id,
        target_status=ProtectionSessionStatus.cancelled,
        request_id=request_id,
    )
