"""RUKO Maintenance — Lightweight startup expiration and cleanup."""

from __future__ import annotations

from datetime import timedelta

from app.database.models.auth_session import AuthSession
from app.database.models.pairing_invite import PairingInvite
from app.utils.timestamps import utcnow
from sqlalchemy.orm import Session


def run_startup_cleanup(db: Session) -> dict[str, int]:
    """
    Mark expired pairing invites and purge stale expired auth sessions.

    Intentionally lightweight and bounded for single-process startup.
    """
    now = utcnow()
    expired_invites = (
        db.query(PairingInvite)
        .filter(
            PairingInvite.status == "active",
            PairingInvite.expires_at <= now,
        )
        .update({"status": "expired"}, synchronize_session=False)
    )

    # Retain revoked/expired sessions for 7 days past expiry for audit troubleshooting.
    purge_cutoff = now - timedelta(days=7)
    purged_sessions = (
        db.query(AuthSession)
        .filter(AuthSession.expires_at <= purge_cutoff)
        .delete(synchronize_session=False)
    )

    db.commit()
    return {
        "expired_invites": int(expired_invites),
        "purged_sessions": int(purged_sessions),
    }
