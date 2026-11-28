"""RUKO Protection — Deterministic Module 02 protection session state machine."""

from __future__ import annotations

from enum import Enum

from app.core.exceptions import ConflictError, ErrorCode


class ProtectionSessionStatus(str, Enum):
    """Module 02 session lifecycle states (no active audio processing yet)."""

    created = "created"
    ready = "ready"
    ended = "ended"
    cancelled = "cancelled"


ALLOWED_TRANSITIONS: dict[ProtectionSessionStatus, set[ProtectionSessionStatus]] = {
    ProtectionSessionStatus.created: {
        ProtectionSessionStatus.ready,
        ProtectionSessionStatus.ended,
        ProtectionSessionStatus.cancelled,
    },
    ProtectionSessionStatus.ready: {
        ProtectionSessionStatus.ended,
        ProtectionSessionStatus.cancelled,
    },
    ProtectionSessionStatus.ended: set(),
    ProtectionSessionStatus.cancelled: set(),
}


def validate_transition(
    current: ProtectionSessionStatus,
    target: ProtectionSessionStatus,
) -> None:
    """Raise INVALID_SESSION_TRANSITION if `current -> target` is disallowed."""
    if target not in ALLOWED_TRANSITIONS[current]:
        raise ConflictError(
            code=ErrorCode.INVALID_SESSION_TRANSITION,
            message=(
                f"Cannot transition protection session from "
                f"'{current.value}' to '{target.value}'."
            ),
        )
