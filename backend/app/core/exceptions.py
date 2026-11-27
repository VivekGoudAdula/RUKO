"""
RUKO Backend — Standardized exception types and error codes.

All application-specific exceptions inherit from RukoError.
HTTP exception handling is done in middleware.py and main.py.
"""

from __future__ import annotations

from enum import Enum


class ErrorCode(str, Enum):
    """
    Machine-readable error codes included in every error response.

    These codes are stable API contracts — do not rename without
    updating clients and documentation.
    """

    VALIDATION_ERROR = "VALIDATION_ERROR"
    NOT_FOUND = "NOT_FOUND"
    BAD_REQUEST = "BAD_REQUEST"
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    CAPABILITY_UNAVAILABLE = "CAPABILITY_UNAVAILABLE"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class RukoError(Exception):
    """
    Base class for all RUKO application exceptions.

    Args:
        code:       Machine-readable error code.
        message:    Human-readable error description.
        status_code: HTTP status code to return.
        details:    Optional list of additional details.
    """

    def __init__(
        self,
        code: ErrorCode,
        message: str,
        status_code: int = 500,
        details: list[str] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or []


class NotFoundError(RukoError):
    """Resource not found."""

    def __init__(self, message: str = "Resource not found.") -> None:
        super().__init__(
            code=ErrorCode.NOT_FOUND,
            message=message,
            status_code=404,
        )


class BadRequestError(RukoError):
    """Malformed or semantically invalid request."""

    def __init__(self, message: str, details: list[str] | None = None) -> None:
        super().__init__(
            code=ErrorCode.BAD_REQUEST,
            message=message,
            status_code=400,
            details=details,
        )


class CapabilityUnavailableError(RukoError):
    """Requested capability is not yet implemented or configured."""

    def __init__(self, capability_id: str) -> None:
        super().__init__(
            code=ErrorCode.CAPABILITY_UNAVAILABLE,
            message=f"Capability '{capability_id}' is not available in this build.",
            status_code=503,
        )
