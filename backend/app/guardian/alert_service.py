"""RUKO Guardian — Alert creation, deduplication, acknowledgement, and escalation."""

from __future__ import annotations

import threading
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.features import is_phase3_enabled
from app.database.models.guardian_alert import GuardianAlert, GuardianAlertDelivery
from app.database.models.user import User
from app.database.session import get_session_factory
from app.domains.guardians.permissions import GuardianPermission
from app.guardian.authorization import (
    can_guardian_access_alert,
    get_authorized_alert_guardians,
)
from app.guardian.config import (
    ALERT_EXPIRY_SECONDS,
    ESCALATION_DELAY_SECONDS,
    MAX_ALERTS_PAGE,
)
from app.guardian.delivery_service import dispatch_delivery_to_guardian, serialize_alert
from app.guardian.events import GuardianEvent, guardian_events
from app.guardian.schemas import GuardianAlertResponse
from app.guardian.timeline_service import record_timeline_event
from app.utils.timestamps import utcnow


def _schedule_secondary_escalation(alert_id: str) -> None:
    """If primary guardian has not acknowledged within 30s, notify secondary authorized guardian."""

    def _run() -> None:
        if not is_phase3_enabled():
            return
        db = get_session_factory()()
        try:
            alert = db.query(GuardianAlert).filter(GuardianAlert.id == alert_id).one_or_none()
            if alert is None or alert.state != "active" or utcnow() >= alert.expires_at:
                return
            deliveries = (
                db.query(GuardianAlertDelivery)
                .filter(GuardianAlertDelivery.alert_id == alert_id)
                .order_by(GuardianAlertDelivery.priority_rank.asc())
                .all()
            )
            if any(d.delivery_state == "acknowledged" for d in deliveries):
                return
            secondary = [
                d for d in deliveries if d.priority_rank > 0 and d.delivery_state == "pending"
            ]
            if not secondary:
                return
            target = secondary[0]
            record_timeline_event(
                db,
                alert_id=alert.id,
                protection_session_id=alert.protection_session_id,
                elder_id=alert.elder_id,
                actor_user_id=target.guardian_id,
                event_type="guardian.escalation.requested",
                summary_code="escalated_to_secondary_guardian",
            )
            db.commit()
            dispatch_delivery_to_guardian(db, alert=alert, delivery=target)
        finally:
            db.close()

    timer = threading.Timer(ESCALATION_DELAY_SECONDS, _run)
    timer.daemon = True
    timer.start()


def create_guardian_alert(
    db: Session,
    *,
    elder_id: str,
    protection_session_id: str,
    call_id: str | None,
    source_assessment_id: str | None,
    source_intervention_id: str | None,
    trigger_type: str,
    severity: str,
    suspected_category: str,
    safe_summary: str,
    signal_codes: list[str],
    explanation_codes: list[str],
    dedup_key: str,
    require_consent: bool = True,
) -> GuardianAlert | None:
    """
    Create a deduplicated GuardianAlert and per-guardian delivery rows,
    dispatching immediately to the primary authorized guardian (and others if manual).
    """
    if not is_phase3_enabled():
        return None
    existing = (
        db.query(GuardianAlert)
        .filter(
            GuardianAlert.protection_session_id == protection_session_id,
            GuardianAlert.dedup_key == dedup_key,
            GuardianAlert.state == "active",
        )
        .first()
    )
    if existing is not None:
        return None

    links = get_authorized_alert_guardians(
        db, elder_id=elder_id, require_consent=require_consent
    )
    if not links:
        return None

    now = utcnow()
    alert = GuardianAlert(
        elder_id=elder_id,
        protection_session_id=protection_session_id,
        call_id=call_id,
        source_assessment_id=source_assessment_id,
        source_intervention_id=source_intervention_id,
        trigger_type=trigger_type,
        severity=severity,
        suspected_category=suspected_category,
        safe_summary=safe_summary[:500],
        signal_codes=signal_codes[:12],
        explanation_codes=explanation_codes[:16],
        dedup_key=dedup_key[:190],
        state="active",
        created_at=now,
        expires_at=now + timedelta(seconds=ALERT_EXPIRY_SECONDS),
    )
    db.add(alert)
    db.flush()

    deliveries: list[GuardianAlertDelivery] = []
    for idx, link in enumerate(links):
        d = GuardianAlertDelivery(
            alert_id=alert.id,
            guardian_id=link.guardian_id,
            priority_rank=idx,
            delivery_state="pending",
        )
        db.add(d)
        deliveries.append(d)

    record_timeline_event(
        db,
        alert_id=alert.id,
        protection_session_id=protection_session_id,
        elder_id=elder_id,
        event_type="guardian.alert.created",
        summary_code=f"alert_created_{trigger_type}",
        detail_code=suspected_category,
    )
    db.commit()
    db.refresh(alert)

    # Notify primary guardian immediately; notify all on explicit manual assistance request.
    to_dispatch = deliveries if trigger_type == "manual_request" else deliveries[:1]
    for d in to_dispatch:
        dispatch_delivery_to_guardian(db, alert=alert, delivery=d)

    if trigger_type != "manual_request" and len(deliveries) > 1:
        _schedule_secondary_escalation(alert.id)

    guardian_events.publish(
        GuardianEvent(
            event_type="guardian.alert.created",
            protection_session_id=protection_session_id,
            elder_id=elder_id,
            payload={"alert_id": alert.id, "severity": severity, "trigger_type": trigger_type},
        )
    )
    return alert


def list_guardian_alerts(db: Session, *, guardian_id: str) -> list[GuardianAlertResponse]:
    rows = (
        db.query(GuardianAlertDelivery, GuardianAlert)
        .join(GuardianAlert, GuardianAlert.id == GuardianAlertDelivery.alert_id)
        .filter(GuardianAlertDelivery.guardian_id == guardian_id)
        .order_by(GuardianAlert.created_at.desc())
        .limit(MAX_ALERTS_PAGE)
        .all()
    )
    results: list[GuardianAlertResponse] = []
    for delivery, alert in rows:
        allowed, _, _, link, _ = can_guardian_access_alert(
            db,
            guardian_id=guardian_id,
            alert_id=alert.id,
            required_permission=GuardianPermission.receive_risk_alerts,
        )
        if not allowed or link is None:
            continue
        full_detail = GuardianPermission.view_incident_summary.value in (link.permissions or [])
        results.append(serialize_alert(db, alert=alert, delivery=delivery, full_detail=full_detail))
    return results


def acknowledge_guardian_alert(
    db: Session,
    *,
    guardian_id: str,
    alert_id: str,
) -> tuple[GuardianAlertResponse | None, str | None]:
    allowed, alert, delivery, link, err = can_guardian_access_alert(
        db,
        guardian_id=guardian_id,
        alert_id=alert_id,
        required_permission=GuardianPermission.acknowledge_alerts,
    )
    if not allowed or alert is None or delivery is None or link is None:
        return None, err or "Not authorized to acknowledge alert."

    now = utcnow()
    if delivery.delivery_state != "acknowledged":
        delivery.delivery_state = "acknowledged"
        delivery.acknowledged_at = now
        if delivery.delivered_at is None:
            delivery.delivered_at = now
        alert.state = "acknowledged"
        record_timeline_event(
            db,
            alert_id=alert.id,
            protection_session_id=alert.protection_session_id,
            elder_id=alert.elder_id,
            actor_user_id=guardian_id,
            event_type="guardian.alert.acknowledged",
            summary_code="guardian_acknowledged_alert",
        )
        db.commit()

    guardian_user = db.query(User).filter(User.id == guardian_id).one_or_none()
    g_name = guardian_user.display_name if guardian_user else "Guardian"
    guardian_events.send_to_elder_session(
        alert.protection_session_id,
        "guardian.alert.acknowledged",
        {
            "alert_id": alert.id,
            "protection_session_id": alert.protection_session_id,
            "guardian_display_name": g_name,
        },
    )
    guardian_events.publish(
        GuardianEvent(
            event_type="guardian.alert.acknowledged",
            protection_session_id=alert.protection_session_id,
            elder_id=alert.elder_id,
            guardian_id=guardian_id,
            payload={"alert_id": alert.id, "guardian_display_name": g_name},
        )
    )
    full_detail = GuardianPermission.view_incident_summary.value in (link.permissions or [])
    return serialize_alert(db, alert=alert, delivery=delivery, full_detail=full_detail), None
