"""RUKO Authentication — Session creation, CSRF rotation, and logout."""

from __future__ import annotations

from datetime import timedelta

from app.core.config import settings
from app.core.exceptions import ErrorCode, UnauthorizedError
from app.database.models.auth_session import AuthSession
from app.database.models.user import User
from app.domains.audit.service import record_audit_event
from app.security.passwords import (
    hash_password,
    needs_rehash,
    verify_dummy_password,
    verify_password,
)
from app.security.tokens import generate_opaque_token, hash_token
from app.utils.timestamps import utcnow
from sqlalchemy.orm import Session


def login_user(
    db: Session,
    *,
    username: str,
    password: str,
    request_id: str | None = None,
) -> tuple[User, str, str]:
    """
    Authenticate credentials and issue a fresh server-side session + CSRF token.

    Returns `(user, raw_session_token, raw_csrf_token)`.
    """
    user = db.query(User).filter(User.username == username).one_or_none()
    if user is None:
        verify_dummy_password(password)
        record_audit_event(
            db,
            actor_user_id=None,
            event_type="login_failed",
            resource_type="auth_session",
            outcome="denied",
            request_id=request_id,
            safe_metadata={"reason": "invalid_credentials"},
        )
        db.commit()
        raise UnauthorizedError(
            code=ErrorCode.INVALID_CREDENTIALS,
            message="Invalid username or password.",
        )

    if not user.is_active or not verify_password(user.password_hash, password):
        record_audit_event(
            db,
            actor_user_id=user.id,
            event_type="login_failed",
            resource_type="auth_session",
            outcome="denied",
            request_id=request_id,
            safe_metadata={"reason": "invalid_credentials"},
        )
        db.commit()
        raise UnauthorizedError(
            code=ErrorCode.INVALID_CREDENTIALS,
            message="Invalid username or password.",
        )

    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)

    raw_session_token = generate_opaque_token()
    raw_csrf_token = generate_opaque_token()
    now = utcnow()
    expires_at = now + timedelta(hours=settings.ruko_auth_session_ttl_hours)

    session = AuthSession(
        user_id=user.id,
        token_hash=hash_token(raw_session_token),
        csrf_token_hash=hash_token(raw_csrf_token),
        created_at=now,
        last_seen_at=now,
        expires_at=expires_at,
    )
    db.add(session)
    record_audit_event(
        db,
        actor_user_id=user.id,
        event_type="login_succeeded",
        resource_type="auth_session",
        resource_id=session.id,
        request_id=request_id,
    )
    db.commit()
    return user, raw_session_token, raw_csrf_token


def issue_fresh_csrf_token(db: Session, session: AuthSession) -> str:
    """Rotate and return a fresh CSRF token bound to the active session."""
    raw_csrf = generate_opaque_token()
    session.csrf_token_hash = hash_token(raw_csrf)
    db.commit()
    return raw_csrf


def logout_session(
    db: Session,
    session: AuthSession,
    *,
    request_id: str | None = None,
) -> None:
    """Revoke the current authentication session."""
    now = utcnow()
    session.revoked_at = now
    record_audit_event(
        db,
        actor_user_id=session.user_id,
        event_type="logout",
        resource_type="auth_session",
        resource_id=session.id,
        request_id=request_id,
    )
    db.commit()


def logout_all_sessions(
    db: Session,
    user_id: str,
    *,
    request_id: str | None = None,
) -> int:
    """Revoke all active authentication sessions belonging to `user_id`."""
    now = utcnow()
    sessions = (
        db.query(AuthSession)
        .filter(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
        .all()
    )
    for item in sessions:
        item.revoked_at = now
    record_audit_event(
        db,
        actor_user_id=user_id,
        event_type="logout",
        resource_type="auth_session",
        request_id=request_id,
        safe_metadata={"scope": "all", "count": len(sessions)},
    )
    db.commit()
    return len(sessions)
