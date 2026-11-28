"""RUKO Audit — Security audit event recording service."""

from __future__ import annotations

from typing import Any

from app.database.models.audit_event import AuditEvent
from sqlalchemy.orm import Session


def record_audit_event(
    db: Session,
    *,
    actor_user_id: str | None,
    event_type: str,
    resource_type: str,
    resource_id: str | None = None,
    outcome: str = "success",
    request_id: str | None = None,
    safe_metadata: dict[str, Any] | None = None,
) -> AuditEvent:
    """
    Append a security-relevant audit event to the current transaction.

    Caller must never pass plaintext passwords, tokens, pairing codes,
    or full telephone numbers in `safe_metadata`.
    """
    event = AuditEvent(
        actor_user_id=actor_user_id,
        event_type=event_type,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=outcome,
        request_id=request_id,
        safe_metadata=safe_metadata or {},
    )
    db.add(event)
    return event
