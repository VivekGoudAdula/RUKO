"""RUKO Guardian — Permission-filtered safety timeline persistence."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.database.models.guardian_alert import GuardianTimelineEvent
from app.guardian.config import MAX_TIMELINE_EVENTS
from app.guardian.schemas import TimelineEventResponse


def record_timeline_event(
    db: Session,
    *,
    protection_session_id: str,
    elder_id: str,
    event_type: str,
    summary_code: str,
    alert_id: str | None = None,
    actor_user_id: str | None = None,
    detail_code: str | None = None,
) -> GuardianTimelineEvent:
    """Persist a minimal non-transcript safety timeline event."""
    item = GuardianTimelineEvent(
        alert_id=alert_id,
        protection_session_id=protection_session_id,
        elder_id=elder_id,
        actor_user_id=actor_user_id,
        event_type=event_type,
        summary_code=summary_code,
        detail_code=detail_code,
    )
    db.add(item)
    db.flush()
    return item


def list_alert_timeline(
    db: Session,
    *,
    alert_id: str,
    protection_session_id: str,
    full_detail: bool,
) -> list[TimelineEventResponse]:
    """
    Return timeline entries for an alert/session.
    Alert-only guardians receive only alert lifecycle entries (not detailed risk/playback entries).
    """
    rows = (
        db.query(GuardianTimelineEvent)
        .filter(GuardianTimelineEvent.protection_session_id == protection_session_id)
        .order_by(GuardianTimelineEvent.created_at.asc())
        .limit(MAX_TIMELINE_EVENTS)
        .all()
    )
    alert_only_types = {
        "guardian.alert.created",
        "guardian.alert.delivered",
        "guardian.alert.acknowledged",
        "guardian.safety_check.requested",
        "guardian.safety_check.responded",
        "guardian.contact.requested",
    }
    filtered = [
        r
        for r in rows
        if (r.alert_id in (None, alert_id))
        and (full_detail or r.event_type in alert_only_types)
    ]
    return [
        TimelineEventResponse(
            id=r.id,
            alert_id=r.alert_id,
            protection_session_id=r.protection_session_id,
            event_type=r.event_type,
            summary_code=r.summary_code,
            detail_code=r.detail_code if full_detail else None,
            created_at=r.created_at,
        )
        for r in filtered
    ]
