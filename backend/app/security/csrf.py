"""
RUKO Security — Cross-Site Request Forgery (CSRF) & Origin protection.

Protects cookie-authenticated state-changing requests via:
  1. Origin / Referer validation against configured same-origin or allowed dev origins.
  2. Session-bound X-CSRF-Token header verification (HMAC-compared against stored digest).
"""

from __future__ import annotations

import hmac
from urllib.parse import urlparse

from app.core.config import settings
from app.core.exceptions import ErrorCode, ForbiddenError
from app.security.tokens import hash_token
from fastapi import Request

CSRF_HEADER_NAME = "X-CSRF-Token"


def _extract_origin(request: Request) -> str | None:
    origin = request.headers.get("origin")
    if origin:
        return origin.rstrip("/")
    referer = request.headers.get("referer")
    if referer:
        parsed = urlparse(referer)
        if parsed.scheme and parsed.netloc:
            return f"{parsed.scheme}://{parsed.netloc}"
    return None


def validate_request_origin(request: Request) -> None:
    """
    Validate Origin/Referer on state-changing requests when present.

    Rejects cross-origin requests from untrusted origins.
    """
    origin = _extract_origin(request)
    if origin is None:
        return

    host = request.headers.get("host", "")
    same_origins = {f"http://{host}", f"https://{host}"} if host else set()
    allowed = set(settings.ruko_allowed_origins) | same_origins
    if origin not in allowed:
        raise ForbiddenError(
            code=ErrorCode.CSRF_VALIDATION_FAILED,
            message="Cross-origin request rejected.",
        )


def validate_csrf_token(request: Request, expected_csrf_hash: str) -> None:
    """Verify X-CSRF-Token header against the authenticated session's CSRF digest."""
    validate_request_origin(request)

    supplied = request.headers.get(CSRF_HEADER_NAME, "").strip()
    if not supplied:
        raise ForbiddenError(
            code=ErrorCode.CSRF_VALIDATION_FAILED,
            message="CSRF token is missing.",
        )

    supplied_hash = hash_token(supplied)
    if not hmac.compare_digest(supplied_hash, expected_csrf_hash):
        raise ForbiddenError(
            code=ErrorCode.CSRF_VALIDATION_FAILED,
            message="CSRF token is invalid.",
        )
