"""RUKO Guardian — Alert delivery state machine, receipts, and reconnect sync."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.database.models.guardian_alert import GuardianAlert, GuardianAlertDelivery, SafetyCheck
from app.database.models.user import User
from app.domains.guardians.permissions import GuardianPermission
from app.guardian.authorization import (
    can_guardian_access_alert,
    get_authorized_alert_guardians,
)
from app.guardian.events import GuardianEvent, guardian_events
from app.guardian.schemas import GuardianAlertResponse
from app.guardian.timeline_service import record_timeline_event
from app.utils.timestamps import utcnow


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def serialize_alert(
    db: Session,
    *,
    alert: GuardianAlert,
    delivery: GuardianAlertDelivery,
    full_detail: bool = True,
) -> GuardianAlertResponse:
    elder = db.query(User).filter(User.id == alert.elder_id).one_or_none()
    latest_check = (
        db.query(SafetyCheck)
        .filter(SafetyCheck.alert_id == alert.id)
        .order_by(SafetyCheck.requested_at.desc())
        .first()
    )
    return GuardianAlertResponse(
        alert_id=alert.id,
        protection_session_id=alert.protection_session_id,
        call_id=alert.call_id,
        elder_id=alert.elder_id,
        elder_display_name=elder.display_name if elder else "Elder",
        severity=alert.severity,
        suspected_category=alert.suspected_category if full_detail else "alert_only",
        signals=list(alert.signal_codes) if full_detail else [],
        explanation_codes=list(alert.explanation_codes),
        summary=alert.safe_summary,
        recommended_action="contact_elder",
        trigger_type=alert.trigger_type,
        created_at=alert.created_at,
        expires_at=alert.expires_at,
        delivery_state=delivery.delivery_state,  # type: ignore[arg-type]
        safety_check_state=latest_check.state if latest_check else "not_requested",  # type: ignore[arg-type]
        latest_safety_check_id=latest_check.id if latest_check else None,
        identity_verified=False,
    )


def dispatch_delivery_to_guardian(
    db: Session,
    *,
    alert: GuardianAlert,
    delivery: GuardianAlertDelivery,
) -> bool:
    """Transmit alert to connected /ws/guardian client(s) if authorized and non-expired."""
    now = utcnow()
    if _as_utc(alert.expires_at) <= now:
        delivery.delivery_state = "expired"
        alert.state = "expired"
        db.commit()
        return False

    allowed, _, _, _, _ = can_guardian_access_alert(
        db,
        guardian_id=delivery.guardian_id,
        alert_id=alert.id,
        required_permission=GuardianPermission.receive_risk_alerts,
    )
    if not allowed:
        delivery.delivery_state = "cancelled"
        delivery.cancelled_at = now
        db.commit()
        return False

    payload = serialize_alert(db, alert=alert, delivery=delivery).model_dump(mode="json")
    sent = guardian_events.send_to_guardian(delivery.guardian_id, "guardian.alert.created", payload)
    if sent:
        delivery.attempt_count += 1
        if delivery.delivery_state == "pending":
            delivery.delivery_state = "sent"
            delivery.sent_at = now
        db.commit()
        guardian_events.send_to_elder_session(
            alert.protection_session_id,
            "guardian.support.updated",
            {"protection_session_id": alert.protection_session_id, "status": "alert_sent"},
        )
    return sent


def confirm_delivery_receipt(
    db: Session,
    *,
    guardian_id: str,
    alert_id: str,
) -> GuardianAlertResponse | None:
    """Idempotently mark delivery as 'delivered' upon validated guardian client receipt."""
    allowed, alert, delivery, _, _ = can_guardian_access_alert(
        db,
        guardian_id=guardian_id,
        alert_id=alert_id,
        required_permission=GuardianPermission.receive_risk_alerts,
    )
    if not allowed or alert is None or delivery is None:
        return None

    now = utcnow()
    if delivery.delivery_state in ("pending", "sent"):
        delivery.delivery_state = "delivered"
        delivery.delivered_at = now
        record_timeline_event(
            db,
            alert_id=alert.id,
            protection_session_id=alert.protection_session_id,
            elder_id=alert.elder_id,
            actor_user_id=guardian_id,
            event_type="guardian.alert.delivered",
            summary_code="alert_delivered_to_guardian",
        )
        db.commit()
        guardian_events.send_to_elder_session(
            alert.protection_session_id,
            "guardian.alert.received",
            {"alert_id": alert.id, "protection_session_id": alert.protection_session_id},
        )
        guardian_events.publish(
            GuardianEvent(
                event_type="guardian.alert.received",
                protection_session_id=alert.protection_session_id,
                elder_id=alert.elder_id,
                guardian_id=guardian_id,
                payload={"alert_id": alert.id},
            )
        )
    return serialize_alert(db, alert=alert, delivery=delivery)


def deliver_pending_on_connect(db: Session, *, guardian_id: str) -> int:
    """Deliver eligible pending/sent alerts when a guardian connects or reconnects."""
    rows = (
        db.query(GuardianAlertDelivery, GuardianAlert)
        .join(GuardianAlert, GuardianAlert.id == GuardianAlertDelivery.alert_id)
        .filter(
            GuardianAlertDelivery.guardian_id == guardian_id,
            GuardianAlertDelivery.delivery_state.in_(("pending", "sent")),
            GuardianAlert.state == "active",
        )
        .order_by(GuardianAlert.created_at.desc())
        .limit(20)
        .all()
    )
    count = 0
    for delivery, alert in rows:
        if dispatch_delivery_to_guardian(db, alert=alert, delivery=delivery):
            count += 1
    return count


def cancel_active_alerts_for_elder(db: Session, *, elder_id: str, reason: str) -> None:
    """Cancel pending/sent deliveries when consent is revoked or monitoring ends."""
    now = utcnow()
    alerts = (
        db.query(GuardianAlert)
        .filter(GuardianAlert.elder_id == elder_id, GuardianAlert.state == "active")
        .all()
    )
    for alert in alerts:
        deliveries = (
            db.query(GuardianAlertDelivery)
            .filter(
                GuardianAlertDelivery.alert_id == alert.id,
                GuardianAlertDelivery.delivery_state.in_(("pending", "sent")),
            )
            .all()
        )
        for d in deliveries:
            d.delivery_state = "cancelled"
            d.cancelled_at = now
            guardian_events.send_to_guardian(
                d.guardian_id,
                "guardian.alert.cancelled",
                {"alert_id": alert.id, "reason": reason},
            )
    db.commit()


def get_authorized_guardian_count(
    db: Session, *, elder_id: str, require_consent: bool = True
) -> int:
    return len(
        get_authorized_alert_guardians(db, elder_id=elder_id, require_consent=require_consent)
    )
