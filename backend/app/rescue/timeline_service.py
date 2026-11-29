"""RUKO Rescue — Incident chronology builder using actual recorded events."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.database.models.guardian_alert import GuardianTimelineEvent
from app.database.models.incident import Incident


def build_incident_chronology(db: Session, *, incident: Incident) -> list[dict[str, str]]:
    """Return chronological factual events that actually occurred for the session."""
    rows = (
        db.query(GuardianTimelineEvent)
        .filter(GuardianTimelineEvent.protection_session_id == incident.protection_session_id)
        .order_by(GuardianTimelineEvent.created_at.asc())
        .limit(100)
        .all()
    )
    items: list[dict[str, str]] = [
        {
            "timestamp": incident.started_at.strftime("%Y-%m-%d %H:%M:%S UTC"),
            "event": f"Protection monitoring started ({incident.source_mode})",
        }
    ]
    for r in rows:
        label = r.summary_code.replace("_", " ").capitalize()
        if r.detail_code:
            label = f"{label} ({r.detail_code.replace('_', ' ')})"
        items.append(
            {
                "timestamp": r.created_at.strftime("%Y-%m-%d %H:%M:%S UTC"),
                "event": label,
            }
        )
    if incident.ended_at is not None:
        items.append(
            {
                "timestamp": incident.ended_at.strftime("%Y-%m-%d %H:%M:%S UTC"),
                "event": "Protection session ended",
            }
        )
    return items
