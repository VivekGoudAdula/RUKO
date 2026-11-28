"""
RUKO Security — Reusable FastAPI authentication and authorization dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from app.core.config import settings
from app.core.exceptions import ErrorCode, ForbiddenError, UnauthorizedError
from app.database.models.auth_session import AuthSession
from app.database.models.user import User
from app.database.session import get_db
from app.security.csrf import validate_csrf_token
from app.security.tokens import hash_token
from app.utils.timestamps import utcnow
from fastapi import Depends, Request
from sqlalchemy.orm import Session


@dataclass(frozen=True)
class AuthenticatedContext:
    """Resolved server-side identity and active session for the current request."""

    user: User
    session: AuthSession


def get_current_auth(
    request: Request,
    db: Session = Depends(get_db),
) -> AuthenticatedContext:
    """
    Resolve the current authenticated user from the HttpOnly session cookie.

    Enforces:
      - Presence of session cookie
      - Active, non-revoked session
      - Absolute expiration & idle timeout
      - Active user account
    """
    raw_token = request.cookies.get(settings.ruko_session_cookie_name)
    if not raw_token:
        raise UnauthorizedError(
            code=ErrorCode.AUTHENTICATION_REQUIRED,
            message="Authentication is required.",
        )

    digest = hash_token(raw_token)
    session = db.query(AuthSession).filter(AuthSession.token_hash == digest).one_or_none()
    if session is None or session.revoked_at is not None:
        raise UnauthorizedError(
            code=ErrorCode.AUTHENTICATION_REQUIRED,
            message="Authentication session is invalid or has been revoked.",
        )

    now = utcnow()
    if session.expires_at <= now:
        raise UnauthorizedError(
            code=ErrorCode.SESSION_EXPIRED,
            message="Authentication session has expired.",
        )

    idle_deadline = session.last_seen_at + timedelta(hours=settings.ruko_auth_idle_timeout_hours)
    if idle_deadline <= now:
        raise UnauthorizedError(
            code=ErrorCode.SESSION_EXPIRED,
            message="Authentication session expired due to inactivity.",
        )

    user = db.query(User).filter(User.id == session.user_id).one_or_none()
    if user is None or not user.is_active:
        raise UnauthorizedError(
            code=ErrorCode.AUTHENTICATION_REQUIRED,
            message="Account is inactive or unavailable.",
        )

    # Bounded last_seen_at update to avoid DB writes on every single read.
    interval = settings.ruko_last_seen_update_interval_seconds
    if (now - session.last_seen_at).total_seconds() >= interval:
        session.last_seen_at = now
        db.commit()

    return AuthenticatedContext(user=user, session=session)


def get_current_user(
    auth: AuthenticatedContext = Depends(get_current_auth),
) -> User:
    """Return the authenticated User."""
    return auth.user


def require_csrf(
    request: Request,
    auth: AuthenticatedContext = Depends(get_current_auth),
) -> AuthenticatedContext:
    """Enforce CSRF token and Origin validation on state-changing routes."""
    validate_csrf_token(request, auth.session.csrf_token_hash)
    return auth


def require_elder(
    auth: AuthenticatedContext = Depends(get_current_auth),
) -> User:
    """Require an authenticated user with the `elder` role."""
    if auth.user.role != "elder":
        raise ForbiddenError(
            message="This action is only available to elder accounts.",
        )
    return auth.user


def require_guardian(
    auth: AuthenticatedContext = Depends(get_current_auth),
) -> User:
    """Require an authenticated user with the `guardian` role."""
    if auth.user.role != "guardian":
        raise ForbiddenError(
            message="This action is only available to guardian accounts.",
        )
    return auth.user
