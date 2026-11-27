"""
RUKO Backend — HTTP middleware.

Provides:
  - Request correlation via X-Request-ID header.
  - Request duration logging.
  - Sanitization of incoming correlation IDs (prevent log injection).
"""

from __future__ import annotations

import re
import time
import uuid

from app.core.logging import get_logger
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

logger = get_logger(__name__)

# A safe correlation ID: UUID v4 hex, possibly with hyphens.
_SAFE_REQUEST_ID_RE = re.compile(r"^[a-f0-9\-]{8,36}$", re.IGNORECASE)

REQUEST_ID_HEADER = "X-Request-ID"


def _generate_request_id() -> str:
    """Generate a new UUID v4 request identifier."""
    return str(uuid.uuid4())


def _sanitize_request_id(value: str) -> str | None:
    """
    Validate and return a caller-supplied request ID.

    Returns None if the value does not match the expected format,
    preventing log injection via crafted header values.
    """
    stripped = value.strip()
    if _SAFE_REQUEST_ID_RE.match(stripped):
        return stripped
    return None


class RequestCorrelationMiddleware(BaseHTTPMiddleware):
    """
    Attaches a unique request ID to every HTTP request and response.

    Behaviour:
      - Accepts a valid X-Request-ID from the caller.
      - Generates a new UUID if the header is absent or invalid.
      - Stores the ID on request.state.request_id.
      - Echoes the ID in the X-Request-ID response header.
      - Logs request completion with method, path, status and duration.
    """

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: object) -> Response:
        """Process each request, adding correlation and timing."""
        # Determine the request ID.
        incoming = request.headers.get(REQUEST_ID_HEADER, "")
        request_id = (
            _sanitize_request_id(incoming) if incoming else None
        ) or _generate_request_id()

        request.state.request_id = request_id

        start = time.monotonic()
        response: Response = await call_next(request)  # type: ignore[arg-type]
        duration_ms = round((time.monotonic() - start) * 1000, 2)

        response.headers[REQUEST_ID_HEADER] = request_id

        # Avoid flooding logs with repeated health-check noise.
        if request.url.path != "/api/health":
            logger.info(
                "request_completed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                },
            )

        return response
