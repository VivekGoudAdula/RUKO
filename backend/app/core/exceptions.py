"""
RUKO Backend — Standardized exception types and error codes.

All application-specific exceptions inherit from RukoError.
HTTP exception handling is done in main.py.
"""

from __future__ import annotations

from enum import Enum


class ErrorCode(str, Enum):
    """
    Machine-readable error codes included in every error response.
    """

    VALIDATION_ERROR = "VALIDATION_ERROR"
    NOT_FOUND = "NOT_FOUND"
    BAD_REQUEST = "BAD_REQUEST"
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    CAPABILITY_UNAVAILABLE = "CAPABILITY_UNAVAILABLE"
    INTERNAL_ERROR = "INTERNAL_ERROR"

    # --- Module 02 domain error codes -------------------------------
    AUTHENTICATION_REQUIRED = "AUTHENTICATION_REQUIRED"
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    SESSION_EXPIRED = "SESSION_EXPIRED"
    CSRF_VALIDATION_FAILED = "CSRF_VALIDATION_FAILED"
    USERNAME_UNAVAILABLE = "USERNAME_UNAVAILABLE"
    PAIRING_CODE_INVALID = "PAIRING_CODE_INVALID"
    PAIRING_CODE_EXPIRED = "PAIRING_CODE_EXPIRED"
    PAIRING_CODE_REVOKED = "PAIRING_CODE_REVOKED"
    PAIRING_RATE_LIMITED = "PAIRING_RATE_LIMITED"
    GUARDIAN_LINK_NOT_ACTIVE = "GUARDIAN_LINK_NOT_ACTIVE"
    PERMISSION_REQUIRED = "PERMISSION_REQUIRED"
    CONSENT_REQUIRED = "CONSENT_REQUIRED"
    CONTACT_ALREADY_EXISTS = "CONTACT_ALREADY_EXISTS"
    INVALID_SESSION_TRANSITION = "INVALID_SESSION_TRANSITION"
    RATE_LIMITED = "RATE_LIMITED"
    # Module 03
    CALL_BUSY = "CALL_BUSY"
    INVALID_CALL_TRANSITION = "INVALID_CALL_TRANSITION"


class RukoError(Exception):
    """Base class for all RUKO application exceptions."""

    def __init__(
        self,
        code: ErrorCode,
        message: str,
        status_code: int = 500,
        details: list[str] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or []
        self.headers = headers or {}


class NotFoundError(RukoError):
    """Resource not found."""

    def __init__(self, message: str = "Resource not found.") -> None:
        super().__init__(code=ErrorCode.NOT_FOUND, message=message, status_code=404)


class BadRequestError(RukoError):
    """Malformed or semantically invalid request."""

    def __init__(self, message: str, details: list[str] | None = None) -> None:
        super().__init__(
            code=ErrorCode.BAD_REQUEST,
            message=message,
            status_code=400,
            details=details,
        )


class UnauthorizedError(RukoError):
    """Authentication required or credentials invalid."""

    def __init__(
        self,
        code: ErrorCode = ErrorCode.AUTHENTICATION_REQUIRED,
        message: str = "Authentication is required.",
    ) -> None:
        super().__init__(code=code, message=message, status_code=401)


class ForbiddenError(RukoError):
    """Authenticated user lacks permission for the requested action."""

    def __init__(
        self,
        code: ErrorCode = ErrorCode.FORBIDDEN,
        message: str = "You do not have permission to access this resource.",
    ) -> None:
        super().__init__(code=code, message=message, status_code=403)


class ConflictError(RukoError):
    """State or uniqueness conflict."""

    def __init__(self, code: ErrorCode, message: str) -> None:
        super().__init__(code=code, message=message, status_code=409)


class RateLimitError(RukoError):
    """Too many requests for a protected endpoint."""

    def __init__(
        self,
        code: ErrorCode = ErrorCode.RATE_LIMITED,
        message: str = "Too many attempts. Please wait before trying again.",
        retry_after_seconds: int = 60,
    ) -> None:
        super().__init__(
            code=code,
            message=message,
            status_code=429,
            headers={"Retry-After": str(retry_after_seconds)},
        )


class CapabilityUnavailableError(RukoError):
    """Requested capability is not yet implemented or configured."""

    def __init__(self, capability_id: str) -> None:
        super().__init__(
            code=ErrorCode.CAPABILITY_UNAVAILABLE,
            message=f"Capability '{capability_id}' is not available in this build.",
            status_code=503,
        )


class PhaseFeatureDisabledError(RukoError):
    """Requested feature is implemented for a future product phase and currently disabled."""

    def __init__(self, feature_name: str, required_phase: int = 3) -> None:
        super().__init__(
            code=ErrorCode.CAPABILITY_UNAVAILABLE,
            message=(
                f"Feature '{feature_name}' is reserved for Round {required_phase} "
                "and is disabled in the current release."
            ),
            status_code=503,
        )
