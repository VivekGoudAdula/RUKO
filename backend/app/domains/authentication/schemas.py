"""RUKO Authentication — Schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class LoginRequest(BaseModel):
    """Credential login payload."""

    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        return value.strip().lower()


class CsrfResponse(BaseModel):
    """Session-bound CSRF token response."""

    csrf_token: str


class LogoutResponse(BaseModel):
    """Standard logout confirmation."""

    logged_out: bool = True
