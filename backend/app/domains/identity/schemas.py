"""RUKO Identity — Pydantic schemas and validation."""

from __future__ import annotations

import re
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator

USERNAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_.-]{2,31}$")
SUPPORTED_LOCALES = ("en-IN", "hi-IN", "te-IN", "ta-IN", "bn-IN")


class UserRole(str, Enum):
    """Permitted account roles (public admin registration is disallowed)."""

    elder = "elder"
    guardian = "guardian"


class RegisterRequest(BaseModel):
    """Account registration payload."""

    username: str = Field(min_length=3, max_length=32)
    display_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=15, max_length=128)
    role: UserRole
    preferred_locale: str = "en-IN"

    @field_validator("username")
    @classmethod
    def normalize_and_validate_username(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not USERNAME_PATTERN.match(normalized):
            raise ValueError(
                "Username must be 3–32 characters using lowercase letters, "
                "numbers, dots, hyphens, or underscores."
            )
        return normalized

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Display name cannot be blank.")
        return cleaned

    @field_validator("preferred_locale")
    @classmethod
    def validate_locale(cls, value: str) -> str:
        if value not in SUPPORTED_LOCALES:
            raise ValueError(f"Unsupported locale '{value}'.")
        return value


class UpdateProfileRequest(BaseModel):
    """Explicitly scoped profile update payload (prevents role/ID mass assignment)."""

    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    preferred_locale: str | None = None

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Display name cannot be blank.")
        return cleaned

    @field_validator("preferred_locale")
    @classmethod
    def validate_locale(cls, value: str | None) -> str | None:
        if value is not None and value not in SUPPORTED_LOCALES:
            raise ValueError(f"Unsupported locale '{value}'.")
        return value


class UserPublicResponse(BaseModel):
    """Safe public representation of a user account (never includes password_hash)."""

    id: str
    username: str
    display_name: str
    role: UserRole
    preferred_locale: str
    is_active: bool
    created_at: datetime
