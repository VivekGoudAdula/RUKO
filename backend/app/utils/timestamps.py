"""
RUKO Backend — UTC timestamp utilities.

Centralizes datetime creation to ensure consistency.
All cross-system timestamps must be timezone-aware UTC values.
Naive datetime values are never used for external events.
"""

from __future__ import annotations

from datetime import UTC, datetime


def utcnow() -> datetime:
    """Return the current UTC time as a timezone-aware datetime."""
    return datetime.now(tz=UTC)


def utcnow_iso() -> str:
    """Return the current UTC time as an ISO 8601 string."""
    return utcnow().isoformat(timespec="seconds").replace("+00:00", "Z")
