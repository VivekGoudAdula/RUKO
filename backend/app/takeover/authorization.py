"""RUKO Takeover — Strict elder-only call-scoped authorization checks."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.communication.call_state import ACTIVE_CALL_STATUSES
from app.database.models.call import CallRecord
from app.database.models.protection_session import ProtectionSession
from app.domains.consent.schemas import ConsentScope
from app.domains.consent.service import is_consent_granted


def validate_takeover_authorization(
    db: Session,
    *,
    user_id: str,
    user_role: str,
    call_id: str,
) -> tuple[bool, CallRecord | None, ProtectionSession | None, str | None]:
    """
    Verify authenticated elder owns/receives the active protected WebRTC call
    and holds protection_monitoring consent. Guardians and callers cannot authorize.
    """
    if user_role != "elder":
        return False, None, None, "Only the elder can authorize voice takeover."

    call = db.query(CallRecord).filter(CallRecord.id == call_id).one_or_none()
    if call is None:
        return False, None, None, "Call not found."
    if call.recipient_user_id != user_id:
        return False, call, None, "Only the call recipient elder can authorize takeover."
    if call.status not in ACTIVE_CALL_STATUSES:
        return False, call, None, "Takeover is only available during an active call."
    if not call.protection_requested or not call.protection_session_id:
        return False, call, None, "Protection must be enabled for this call."

    ps = (
        db.query(ProtectionSession)
        .filter(ProtectionSession.id == call.protection_session_id)
        .one_or_none()
    )
    if ps is None or ps.owner_id != user_id or ps.status not in ("created", "ready"):
        return False, call, ps, "Active protection session is required."

    if not is_consent_granted(db, user_id, ConsentScope.protection_monitoring):
        return False, call, ps, "Protection monitoring consent is required."

    return True, call, ps, None
