"""
RUKO Security — HttpOnly session cookie helpers.
"""

from __future__ import annotations

from app.core.config import settings
from fastapi import Response


def set_session_cookie(response: Response, raw_token: str) -> None:
    """Attach the HttpOnly session cookie to an HTTP response."""
    max_age = settings.ruko_auth_session_ttl_hours * 3600
    response.set_cookie(
        key=settings.ruko_session_cookie_name,
        value=raw_token,
        max_age=max_age,
        path="/",
        httponly=True,
        samesite="lax",
        secure=settings.ruko_cookie_secure,
    )


def clear_session_cookie(response: Response) -> None:
    """Expire and clear the session cookie."""
    response.delete_cookie(
        key=settings.ruko_session_cookie_name,
        path="/",
        httponly=True,
        samesite="lax",
        secure=settings.ruko_cookie_secure,
    )
