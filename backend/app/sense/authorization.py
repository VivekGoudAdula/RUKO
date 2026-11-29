"""RUKO Sense — Session generation tokens, authorization checks, and privacy cleanup."""

from __future__ import annotations

import threading

from sqlalchemy.orm import Session

from app.database.models.protection_session import ProtectionSession
from app.domains.consent.schemas import ConsentScope
from app.domains.consent.service import is_consent_granted


class SessionLifecycleRegistry:
    """
    Tracks monotonic generation IDs per protection_session_id so in-flight
    CPU inference never publishes stale transcript or risk events after
    user stop, consent revocation, or session termination.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._generations: dict[str, int] = {}

    def current_generation(self, protection_session_id: str) -> int:
        with self._lock:
            return self._generations.get(protection_session_id, 0)

    def bump_generation(self, protection_session_id: str) -> int:
        with self._lock:
            next_gen = self._generations.get(protection_session_id, 0) + 1
            self._generations[protection_session_id] = next_gen
            return next_gen


session_lifecycle = SessionLifecycleRegistry()


def can_read_session_risk(
    db: Session, *, user_id: str, protection_session_id: str
) -> tuple[bool, str | None]:
    """
    Verify user is the protection session owner and holds monitoring consent.
    Permission-filtered guardian risk summaries belong to Module 07.
    """
    ps = (
        db.query(ProtectionSession)
        .filter(ProtectionSession.id == protection_session_id)
        .one_or_none()
    )
    if ps is None:
        return False, "Protection session not found."

    if ps.owner_id != user_id:
        return False, "Not authorized to access this protection session's risk assessment."

    if not is_consent_granted(db, user_id, ConsentScope.protection_monitoring):
        return False, "Protection monitoring consent is required."
    return True, None


def is_monitoring_authorized(db: Session, *, protection_session_id: str) -> tuple[bool, str, str]:
    """
    Verify session is active and owner still holds protection_monitoring consent.
    Returns (authorized, owner_preferred_locale, reason).
    """
    ps = (
        db.query(ProtectionSession)
        .filter(ProtectionSession.id == protection_session_id)
        .one_or_none()
    )
    if ps is None:
        return False, "en-IN", "Protection session not found."
    if ps.status not in ("created", "ready"):
        return False, ps.preferred_locale or "en-IN", f"Session status is {ps.status}."
    if not is_consent_granted(db, ps.owner_id, ConsentScope.protection_monitoring):
        return False, ps.preferred_locale or "en-IN", "Protection monitoring consent revoked."
    return True, ps.preferred_locale or "en-IN", ""
