"""RUKO Communication — Call lifecycle and screening state definitions."""

from __future__ import annotations

from enum import Enum

from app.core.exceptions import ConflictError, ErrorCode


class CallStatus(str, Enum):
    """Valid WebRTC call lifecycle states (separate from ProtectionSessionStatus)."""

    RINGING = "ringing"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    RECONNECTING = "reconnecting"
    DECLINED = "declined"
    CANCELLED = "cancelled"
    MISSED = "missed"
    ENDED = "ended"
    FAILED = "failed"


class ScreeningStatus(str, Enum):
    """Local trusted-contact screening classification for incoming calls."""

    FAMILIAR_CONTACT = "familiar_contact"
    UNRECOGNIZED_CALLER = "unrecognized_caller"
    CALLER_INFO_UNAVAILABLE = "caller_info_unavailable"


ACTIVE_CALL_STATUSES: frozenset[str] = frozenset(
    {
        CallStatus.RINGING.value,
        CallStatus.CONNECTING.value,
        CallStatus.CONNECTED.value,
        CallStatus.RECONNECTING.value,
    }
)

TERMINAL_CALL_STATUSES: frozenset[str] = frozenset(
    {
        CallStatus.DECLINED.value,
        CallStatus.CANCELLED.value,
        CallStatus.MISSED.value,
        CallStatus.ENDED.value,
        CallStatus.FAILED.value,
    }
)

ALLOWED_CALL_TRANSITIONS: dict[CallStatus, frozenset[CallStatus]] = {
    CallStatus.RINGING: frozenset(
        {
            CallStatus.CONNECTING,
            CallStatus.DECLINED,
            CallStatus.CANCELLED,
            CallStatus.MISSED,
            CallStatus.ENDED,
            CallStatus.FAILED,
        }
    ),
    CallStatus.CONNECTING: frozenset(
        {
            CallStatus.CONNECTED,
            CallStatus.RECONNECTING,
            CallStatus.ENDED,
            CallStatus.FAILED,
        }
    ),
    CallStatus.CONNECTED: frozenset(
        {
            CallStatus.RECONNECTING,
            CallStatus.ENDED,
            CallStatus.FAILED,
        }
    ),
    CallStatus.RECONNECTING: frozenset(
        {
            CallStatus.CONNECTED,
            CallStatus.ENDED,
            CallStatus.FAILED,
        }
    ),
    CallStatus.DECLINED: frozenset(),
    CallStatus.CANCELLED: frozenset(),
    CallStatus.MISSED: frozenset(),
    CallStatus.ENDED: frozenset(),
    CallStatus.FAILED: frozenset(),
}


def validate_call_transition(current: str, target: CallStatus) -> None:
    """Ensure call status transitions follow the deterministic state machine."""
    current_enum = CallStatus(current)
    allowed = ALLOWED_CALL_TRANSITIONS.get(current_enum, frozenset())
    if target not in allowed:
        raise ConflictError(
            code=ErrorCode.INVALID_CALL_TRANSITION,
            message=f"Cannot transition call from '{current_enum.value}' to '{target.value}'.",
        )
