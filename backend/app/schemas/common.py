"""
RUKO Backend — Pydantic schemas for common response shapes.

These schemas define stable API contracts used across endpoints.
Field names use snake_case to match JSON convention.
"""

from __future__ import annotations

from app.core.exceptions import ErrorCode
from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    """
    Standardized error envelope returned for all error responses.

    Example JSON:
        {
          "error": {
            "code": "NOT_FOUND",
            "message": "Resource not found.",
            "details": [],
            "request_id": "abc-123"
          }
        }
    """

    code: ErrorCode
    message: str
    details: list[str] = Field(default_factory=list)
    request_id: str | None = None


class ErrorResponse(BaseModel):
    """Top-level error envelope wrapping ErrorDetail."""

    error: ErrorDetail
