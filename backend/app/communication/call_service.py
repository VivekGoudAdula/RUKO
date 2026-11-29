"""RUKO Communication — Authoritative call lifecycle and protection integration."""

from __future__ import annotations

import asyncio
from datetime import datetime

from sqlalchemy.orm import Session

from app.communication.call_state import (
    ACTIVE_CALL_STATUSES,
    TERMINAL_CALL_STATUSES,
    CallStatus,
    ScreeningStatus,
    validate_call_transition,
)
from app.communication.connection_manager import connection_manager
from app.communication.event_schemas import CallCreateRequest, CallResponse
from app.communication.screening_service import screen_caller
from app.core.config import settings
from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    ErrorCode,
    ForbiddenError,
    NotFoundError,
)
from app.database.models.call import CallRecord
from app.database.models.user import User
from app.database.session import get_session_factory
from app.domains.audit.service import record_audit_event
from app.domains.consent.schemas import ConsentScope
from app.domains.consent.service import is_consent_granted
from app.domains.protection.schemas import ProtectionSessionCreateRequest
from app.domains.protection.service import create_protection_session, mark_session_ready
from app.utils.timestamps import utcnow

_ring_timeout_tasks: dict[str, asyncio.Task[None]] = {}


def _cancel_ring_timeout(call_id: str) -> None:
    task = _ring_timeout_tasks.pop(call_id, None)
    if task is not None and not task.done():
        task.cancel()


async def _ring_timeout_worker(call_id: str, timeout_seconds: int) -> None:
    """Transition an unanswered ringing call to `missed` after `timeout_seconds`."""
    try:
        await asyncio.sleep(timeout_seconds)
    except asyncio.CancelledError:
        return

    db = get_session_factory()()
    try:
        call = db.query(CallRecord).filter(CallRecord.id == call_id).one_or_none()
        if call is None or call.status != CallStatus.RINGING.value:
            return
        call.status = CallStatus.MISSED.value
        call.ended_at = utcnow()
        db.commit()
        payload = {"call_id": call.id, "status": call.status, "reason": "ring_timeout"}
    finally:
        db.close()

    event = {"type": "call.ended", "call_id": call_id, "payload": payload}
    await connection_manager.send_to_user(call.caller_user_id, event)
    await connection_manager.send_to_user(call.recipient_user_id, event)
    _ring_timeout_tasks.pop(call_id, None)


def schedule_ring_timeout(call_id: str) -> None:
    _cancel_ring_timeout(call_id)
    _ring_timeout_tasks[call_id] = asyncio.create_task(
        _ring_timeout_worker(call_id, settings.ruko_call_ring_timeout_seconds)
    )


def _to_call_response(db: Session, call: CallRecord) -> CallResponse:
    users = (
        db.query(User)
        .filter(User.id.in_([call.caller_user_id, call.recipient_user_id]))
        .all()
    )
    by_id = {u.id: u for u in users}
    caller = by_id.get(call.caller_user_id)
    recipient = by_id.get(call.recipient_user_id)

    return CallResponse(
        id=call.id,
        caller_user_id=call.caller_user_id,
        caller_username=caller.username if caller else "unknown",
        caller_display_name=caller.display_name if caller else "Unknown Caller",
        recipient_user_id=call.recipient_user_id,
        recipient_username=recipient.username if recipient else "unknown",
        recipient_display_name=recipient.display_name if recipient else "Unknown Recipient",
        protection_session_id=call.protection_session_id,
        status=CallStatus(call.status),
        screening_status=ScreeningStatus(call.screening_status),
        matched_contact_name=call.matched_contact_name,
        matched_contact_relationship=call.matched_contact_relationship,
        caller_phone_last_four=call.caller_phone_last_four,
        caller_phone_unverified=True,
        protection_requested=call.protection_requested,
        created_at=call.created_at,
        started_at=call.started_at,
        ended_at=call.ended_at,
    )


def get_call_for_participant(db: Session, *, call_id: str, user_id: str) -> CallRecord:
    """Fetch a call only if `user_id` is the caller or recipient."""
    call = db.query(CallRecord).filter(CallRecord.id == call_id).one_or_none()
    if call is None:
        raise NotFoundError(message="Call not found.")
    if user_id not in (call.caller_user_id, call.recipient_user_id):
        raise ForbiddenError(message="You are not a participant of this call.")
    return call


def get_call_response_for_participant(
    db: Session, *, call_id: str, user_id: str
) -> CallResponse:
    call = get_call_for_participant(db, call_id=call_id, user_id=user_id)
    return _to_call_response(db, call)


def list_calls_for_user(db: Session, *, user_id: str, limit: int = 25) -> list[CallResponse]:
    rows = (
        db.query(CallRecord)
        .filter(
            (CallRecord.caller_user_id == user_id) | (CallRecord.recipient_user_id == user_id)
        )
        .order_by(CallRecord.created_at.desc())
        .limit(limit)
        .all()
    )
    return [_to_call_response(db, row) for row in rows]


def _has_active_call(db: Session, user_id: str) -> bool:
    existing = (
        db.query(CallRecord.id)
        .filter(
            ((CallRecord.caller_user_id == user_id) | (CallRecord.recipient_user_id == user_id)),
            CallRecord.status.in_(ACTIVE_CALL_STATUSES),
        )
        .first()
    )
    return existing is not None


def create_call(
    db: Session,
    *,
    caller: User,
    payload: CallCreateRequest,
    request_id: str | None = None,
) -> CallResponse:
    """Create a ringing call to an exact registered account without exposing a directory."""
    normalized_target = payload.recipient_username.strip().lower()
    recipient = (
        db.query(User)
        .filter(User.username == normalized_target, User.is_active.is_(True))
        .one_or_none()
    )
    if recipient is None:
        raise NotFoundError(message="Recipient account was not found or is unavailable.")
    if recipient.id == caller.id:
        raise BadRequestError(message="You cannot call your own account.")

    if _has_active_call(db, caller.id) or _has_active_call(db, recipient.id):
        raise ConflictError(
            code=ErrorCode.CALL_BUSY,
            message="Caller or recipient is already in an active call.",
        )

    screening = screen_caller(
        db,
        recipient_user_id=recipient.id,
        caller_phone_number=payload.caller_phone_number,
    )

    now = utcnow()
    call = CallRecord(
        caller_user_id=caller.id,
        recipient_user_id=recipient.id,
        status=CallStatus.RINGING.value,
        screening_status=screening.status.value,
        matched_contact_name=screening.matched_contact_name,
        matched_contact_relationship=screening.matched_contact_relationship,
        caller_phone_last_four=screening.caller_phone_last_four,
        protection_requested=False,
        created_at=now,
    )
    db.add(call)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=caller.id,
        event_type="call_created",
        resource_type="call",
        resource_id=call.id,
        request_id=request_id,
    )
    db.commit()
    db.refresh(call)
    return _to_call_response(db, call)


def _ensure_protection_session_for_call(
    db: Session, *, call: CallRecord, recipient: User, request_id: str | None
) -> str:
    if not is_consent_granted(db, recipient.id, ConsentScope.protection_monitoring):
        raise ForbiddenError(
            code=ErrorCode.CONSENT_REQUIRED,
            message="Protection monitoring consent must be granted before enabling RUKO protection.",
        )
    if call.protection_session_id:
        return call.protection_session_id

    created = create_protection_session(
        db,
        elder=recipient,
        payload=ProtectionSessionCreateRequest(
            preferred_locale=recipient.preferred_locale,
            monitoring_requested=True,
        ),
        request_id=request_id,
    )
    mark_session_ready(
        db,
        elder=recipient,
        session_id=created.id,
    )
    return created.id


def accept_call(
    db: Session,
    *,
    call_id: str,
    user: User,
    protection_requested: bool,
    request_id: str | None = None,
) -> CallResponse:
    """Explicitly accept a ringing call (recipient only)."""
    call = get_call_for_participant(db, call_id=call_id, user_id=user.id)
    if call.recipient_user_id != user.id:
        raise ForbiddenError(message="Only the recipient can accept an incoming call.")
    validate_call_transition(call.status, CallStatus.CONNECTING)

    if protection_requested:
        call.protection_session_id = _ensure_protection_session_for_call(
            db, call=call, recipient=user, request_id=request_id
        )
        call.protection_requested = True
    else:
        call.protection_requested = False

    call.status = CallStatus.CONNECTING.value
    record_audit_event(
        db,
        actor_user_id=user.id,
        event_type="call_accepted",
        resource_type="call",
        resource_id=call.id,
        request_id=request_id,
    )
    db.commit()
    db.refresh(call)
    _cancel_ring_timeout(call.id)
    return _to_call_response(db, call)


def transition_call_status(
    db: Session,
    *,
    call_id: str,
    user: User,
    target: CallStatus,
    request_id: str | None = None,
) -> CallResponse:
    """Apply a validated call state transition with participant checks."""
    call = get_call_for_participant(db, call_id=call_id, user_id=user.id)
    if target == CallStatus.DECLINED and call.recipient_user_id != user.id:
        raise ForbiddenError(message="Only the recipient can decline a call.")
    if target == CallStatus.CANCELLED and call.caller_user_id != user.id:
        raise ForbiddenError(message="Only the caller can cancel a ringing call.")

    if target == CallStatus.CONNECTED and call.status == CallStatus.CONNECTED.value:
        return _to_call_response(db, call)

    validate_call_transition(call.status, target)
    now: datetime = utcnow()
    call.status = target.value
    if target == CallStatus.CONNECTED and call.started_at is None:
        call.started_at = now
    if target.value in TERMINAL_CALL_STATUSES and call.ended_at is None:
        call.ended_at = now
        _cancel_ring_timeout(call.id)

    record_audit_event(
        db,
        actor_user_id=user.id,
        event_type=f"call_{target.value}",
        resource_type="call",
        resource_id=call.id,
        request_id=request_id,
    )
    db.commit()
    db.refresh(call)
    return _to_call_response(db, call)


def toggle_call_protection(
    db: Session,
    *,
    call_id: str,
    user: User,
    protection_requested: bool,
    request_id: str | None = None,
) -> CallResponse:
    """Allow the recipient (elder) to enable/disable protection preference mid-call."""
    call = get_call_for_participant(db, call_id=call_id, user_id=user.id)
    if call.recipient_user_id != user.id:
        raise ForbiddenError(message="Only the call recipient can change protection settings.")
    if call.status in TERMINAL_CALL_STATUSES:
        raise ConflictError(
            code=ErrorCode.INVALID_CALL_TRANSITION,
            message="Cannot change protection on an ended call.",
        )

    if protection_requested:
        call.protection_session_id = _ensure_protection_session_for_call(
            db, call=call, recipient=user, request_id=request_id
        )
        call.protection_requested = True
    else:
        call.protection_requested = False

    record_audit_event(
        db,
        actor_user_id=user.id,
        event_type="call_protection_changed",
        resource_type="call",
        resource_id=call.id,
        request_id=request_id,
    )
    db.commit()
    db.refresh(call)
    return _to_call_response(db, call)
