"""RUKO Interrupt — Bounded alert deduplication and cooldown scheduler."""

from __future__ import annotations

import time

from app.interrupt.config import (
    ELEVATED_COOLDOWN_SECONDS,
    HIGH_PERSISTENT_REPEAT_SECONDS,
    MAX_AUTO_WARNINGS_PER_SESSION,
    UNCERTAIN_COOLDOWN_SECONDS,
)
from app.interrupt.schemas import InterventionSeverity
from app.interrupt.state_machine import InterventionSessionData


def should_schedule_intervention(
    session: InterventionSessionData,
    *,
    severity: InterventionSeverity,
    dedup_key: str,
    message_id: str,
) -> tuple[bool, str]:
    """
    Enforce session-scoped deduplication, cooldowns, and rate limits
    to prevent repetitive warning loops.
    """
    now = time.monotonic()

    if session.auto_warning_count >= MAX_AUTO_WARNINGS_PER_SESSION:
        return False, "session_warning_cap_reached"

    full_key = f"{dedup_key}:{message_id}"
    last_same = session.seen_dedup_keys.get(full_key)
    if last_same is not None:
        cooldown = (
            HIGH_PERSISTENT_REPEAT_SECONDS
            if severity == InterventionSeverity.HIGH
            else ELEVATED_COOLDOWN_SECONDS
        )
        if (now - last_same) < cooldown:
            return False, "duplicate_within_cooldown"

    last_sev = session.last_warning_by_severity.get(severity.value)
    if last_sev is not None:
        if (
            severity == InterventionSeverity.ELEVATED
            and (now - last_sev) < ELEVATED_COOLDOWN_SECONDS
        ):
            return False, "elevated_cooldown"
        if severity == InterventionSeverity.INFO and (now - last_sev) < UNCERTAIN_COOLDOWN_SECONDS:
            return False, "info_cooldown"
        if (
            severity == InterventionSeverity.HIGH
            and (now - last_sev) < HIGH_PERSISTENT_REPEAT_SECONDS
        ):
            # Allow immediate escalation if previous high warning was for a different category/message
            if session.active_intervention and session.active_intervention.message_id == message_id:
                return False, "high_cooldown"

    session.seen_dedup_keys[full_key] = now
    session.last_warning_by_severity[severity.value] = now
    session.auto_warning_count += 1
    return True, "scheduled"
