"""RUKO Contacts — Schemas for trusted-contact registry."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TrustedContactCreateRequest(BaseModel):
    """Create a trusted contact."""

    display_name: str = Field(min_length=1, max_length=120)
    relationship: str = Field(min_length=1, max_length=64)
    phone_number: str = Field(min_length=4, max_length=32)

    @field_validator("display_name", "relationship")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned


class TrustedContactUpdateRequest(BaseModel):
    """Update a trusted contact (phone replacement must be supplied explicitly)."""

    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    relationship: str | None = Field(default=None, min_length=1, max_length=64)
    phone_number: str | None = Field(default=None, min_length=4, max_length=32)

    @field_validator("display_name", "relationship")
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned


class TrustedContactResponse(BaseModel):
    """Safe public representation (never exposes fingerprint or raw phone)."""

    id: str
    display_name: str
    relationship: str
    masked_phone: str
    created_at: datetime
    updated_at: datetime


class TrustedContactListResponse(BaseModel):
    """List of trusted contacts owned by the authenticated elder."""

    contacts: list[TrustedContactResponse]
