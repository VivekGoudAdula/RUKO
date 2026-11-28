"""RUKO Voice — Strict owner, consent, and call-binding authorization."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.communication.authorization import is_session_still_valid
from app.communication.call_state import ACTIVE_CALL_STATUSES
from app.database.models.call import CallRecord
from app.database.models.protection_session import ProtectionSession
from app.domains.consent.schemas import ConsentScope
from app.domains.consent.service import is_consent_granted
from app.voice.schemas import AudioSourceType


def validate_audio_stream_authorization(
    db: Session,
    *,
    user_id: str,
    auth_session_id: str,
    protection_session_id: str,
    source: AudioSourceType,
    call_id: str | None,
) -> tuple[bool, str | None]:
    """
    Verify active auth session, protection-session ownership, monitoring consent,
    and (for WebRTC sources) active call + protection_requested binding.
    Guardians cannot stream or retrieve private audio.
    """
    if not is_session_still_valid(db, auth_session_id, user_id):
        return False, "Authentication session expired or revoked."

    ps = (
        db.query(ProtectionSession)
        .filter(ProtectionSession.id == protection_session_id)
        .one_or_none()
    )
    if ps is None:
        return False, "Protection session not found."
    if ps.owner_id != user_id:
        return False, "Only the protection session owner can stream audio."
    if ps.status not in ("created", "ready"):
        return False, f"Protection session is '{ps.status}' and cannot accept audio."

    if not is_consent_granted(db, user_id, ConsentScope.protection_monitoring):
        return False, "Protection monitoring consent is required."

    if source in (AudioSourceType.WEBRTC_REMOTE, AudioSourceType.WEBRTC_LOCAL):
        if not call_id:
            return False, "call_id is required for WebRTC audio sources."
        call = db.query(CallRecord).filter(CallRecord.id == call_id).one_or_none()
        if call is None:
            return False, "Associated call not found."
        if user_id not in (call.caller_user_id, call.recipient_user_id):
            return False, "You are not a participant of this call."
        if call.status not in ACTIVE_CALL_STATUSES:
            return False, "Associated call is no longer active."
        if call.protection_session_id != protection_session_id or not call.protection_requested:
            return False, "Protection is not enabled for this call."

    return True, None
