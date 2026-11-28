"""RUKO Communication — WebSocket authentication and origin validation."""

from __future__ import annotations

from urllib.parse import urlparse

from fastapi import WebSocket
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.models.auth_session import AuthSession
from app.database.models.user import User
from app.security.authorization import AuthenticatedContext
from app.security.tokens import hash_token
from app.utils.timestamps import utcnow


def is_allowed_ws_origin(websocket: WebSocket) -> bool:
    """Validate WebSocket Origin header against same-host or configured origins."""
    origin = websocket.headers.get("origin")
    if not origin:
        return True

    parsed_origin = urlparse(origin)
    origin_base = f"{parsed_origin.scheme}://{parsed_origin.netloc}".lower()

    host = websocket.headers.get("host", "").lower()
    if host and parsed_origin.netloc.lower() == host:
        return True

    allowed = {o.lower() for o in settings.cors_origins}
    if not settings.is_production:
        allowed.update(
            {
                "http://127.0.0.1:5173",
                "http://127.0.0.1:3000",
                "http://127.0.0.1:8000",
                "http://localhost:8000",
            }
        )
    return origin_base in allowed


def authenticate_websocket(websocket: WebSocket, db: Session) -> AuthenticatedContext | None:
    """
    Authenticate a WebSocket handshake using the HttpOnly ruko_session cookie.

    Returns AuthenticatedContext when valid, or None if missing/expired/revoked.
    """
    if not is_allowed_ws_origin(websocket):
        return None

    raw_token = websocket.cookies.get(settings.ruko_session_cookie_name)
    if not raw_token:
        return None

    digest = hash_token(raw_token)
    session = db.query(AuthSession).filter(AuthSession.token_hash == digest).one_or_none()
    if session is None or session.revoked_at is not None:
        return None

    now = utcnow()
    if session.expires_at <= now:
        return None

    user = db.query(User).filter(User.id == session.user_id).one_or_none()
    if user is None or not user.is_active:
        return None

    return AuthenticatedContext(user=user, session=session)


def is_session_still_valid(db: Session, session_id: str, user_id: str) -> bool:
    """Revalidate that the session and user remain active during sensitive WS events."""
    session = db.query(AuthSession).filter(AuthSession.id == session_id).one_or_none()
    if session is None or session.revoked_at is not None or session.expires_at <= utcnow():
        return False
    user = db.query(User).filter(User.id == user_id).one_or_none()
    return bool(user is not None and user.is_active)
