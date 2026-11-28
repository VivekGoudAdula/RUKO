"""RUKO Guardian — Safety confirmation checks, contact requests, and elder family status."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy.orm import Session

from app.database.models.guardian_alert import GuardianAlert, GuardianAlertDelivery, SafetyCheck
from app.database.models.user import User
from app.domains.consent.schemas import ConsentScope
from app.domains.consent.service import is_consent_granted
from app.domains.guardians.permissions import GuardianPermission
from app.guardian.authorization import (
    can_guardian_access_alert,
    get_authorized_alert_guardians,
)
from app.guardian.config import SAFETY_CHECK_EXPIRY_SECONDS
from app.guardian.events import GuardianEvent, guardian_events
from app.guardian.schemas import (
    FamilyStatusResponse,
    SafetyCheckResponse,
    SafetyCheckResponseChoice,
)
from app.guardian.timeline_service import record_timeline_event
from app.utils.timestamps import utcnow


def _serialize_check(db: Session, check: SafetyCheck) -> SafetyCheckResponse:
    g_user = db.query(User).filter(User.id == check.requesting_guardian_id).one_or_none()
    return SafetyCheckResponse(
        check_id=check.id,
        alert_id=check.alert_id,
        protection_session_id=check.protection_session_id,
        requesting_guardian_id=check.requesting_guardian_id,
        requesting_guardian_name=g_user.display_name if g_user else "Family guardian",
        elder_id=check.elder_id,
        state=check.state,  # type: ignore[arg-type]
        requested_at=check.requested_at,
        responded_at=check.responded_at,
        expires_at=check.expires_at,
    )


def request_safety_check(
    db: Session,
    *,
    guardian_id: str,
    alert_id: str,
) -> tuple[SafetyCheckResponse | None, str | None]:
    allowed, alert, _, _, err = can_guardian_access_alert(
        db,
        guardian_id=guardian_id,
        alert_id=alert_id,
        required_permission=GuardianPermission.request_safety_check,
    )
    if not allowed or alert is None:
        return None, err or "Not authorized to request safety check."

    now = utcnow()
    check = SafetyCheck(
        alert_id=alert.id,
        protection_session_id=alert.protection_session_id,
        requesting_guardian_id=guardian_id,
        elder_id=alert.elder_id,
        state="requested",
        requested_at=now,
        expires_at=now + timedelta(seconds=SAFETY_CHECK_EXPIRY_SECONDS),
    )
    db.add(check)
    record_timeline_event(
        db,
        alert_id=alert.id,
        protection_session_id=alert.protection_session_id,
        elder_id=alert.elder_id,
        actor_user_id=guardian_id,
        event_type="guardian.safety_check.requested",
        summary_code="safety_check_requested",
    )
    db.commit()
    db.refresh(check)

    dto = _serialize_check(db, check)
    guardian_events.send_to_elder_session(
        alert.protection_session_id,
        "guardian.safety_check.requested",
        dto.model_dump(mode="json"),
    )
    return dto, None


def respond_to_safety_check(
    db: Session,
    *,
    elder_id: str,
    check_id: str,
    choice: SafetyCheckResponseChoice,
) -> tuple[SafetyCheckResponse | None, str | None]:
    """Elder-only explicit safety response. Guardians cannot submit on elder's behalf."""
    check = db.query(SafetyCheck).filter(SafetyCheck.id == check_id).one_or_none()
    if check is None:
        return None, "Safety check not found."
    if check.elder_id != elder_id:
        return None, "Only the elder can respond to this safety check."

    state_map = {
        "safe": "elder_responded_safe",
        "need_help": "elder_responded_need_help",
        "unsure": "elder_responded_unsure",
    }
    check.state = state_map[choice]
    check.responded_at = utcnow()

    record_timeline_event(
        db,
        alert_id=check.alert_id,
        protection_session_id=check.protection_session_id,
        elder_id=elder_id,
        actor_user_id=elder_id,
        event_type="guardian.safety_check.responded",
        summary_code=check.state,
    )
    db.commit()
    db.refresh(check)

    dto = _serialize_check(db, check)
    payload = dto.model_dump(mode="json")
    guardian_events.send_to_guardian(
        check.requesting_guardian_id,
        "guardian.safety_check.responded",
        payload,
    )
    if choice == "need_help":
        for link in get_authorized_alert_guardians(db, elder_id=elder_id, require_consent=False):
            if link.guardian_id != check.requesting_guardian_id:
                guardian_events.send_to_guardian(
                    link.guardian_id,
                    "guardian.safety_check.responded",
                    payload,
                )

    guardian_events.publish(
        GuardianEvent(
            event_type="guardian.safety_check.responded",
            protection_session_id=check.protection_session_id,
            elder_id=elder_id,
            guardian_id=check.requesting_guardian_id,
            payload=payload,
        )
    )
    return dto, None


def request_guardian_contact(
    db: Session,
    *,
    guardian_id: str,
    alert_id: str,
) -> tuple[bool, str | None]:
    allowed, alert, _, _, err = can_guardian_access_alert(
        db,
        guardian_id=guardian_id,
        alert_id=alert_id,
        required_permission=GuardianPermission.receive_risk_alerts,
    )
    if not allowed or alert is None:
        return False, err or "Not authorized."

    g_user = db.query(User).filter(User.id == guardian_id).one_or_none()
    g_name = g_user.display_name if g_user else "Family guardian"

    record_timeline_event(
        db,
        alert_id=alert.id,
        protection_session_id=alert.protection_session_id,
        elder_id=alert.elder_id,
        actor_user_id=guardian_id,
        event_type="guardian.contact.requested",
        summary_code="guardian_attempting_contact",
    )
    db.commit()

    payload = {
        "alert_id": alert.id,
        "protection_session_id": alert.protection_session_id,
        "guardian_id": guardian_id,
        "guardian_username": g_user.username if g_user else None,
        "guardian_display_name": g_name,
    }
    guardian_events.send_to_elder_session(
        alert.protection_session_id,
        "guardian.contact.requested",
        payload,
    )
    guardian_events.publish(
        GuardianEvent(
            event_type="guardian.contact.requested",
            protection_session_id=alert.protection_session_id,
            elder_id=alert.elder_id,
            guardian_id=guardian_id,
            payload=payload,
        )
    )
    return True, None


def get_session_family_status(
    db: Session,
    *,
    elder_id: str,
    protection_session_id: str,
) -> FamilyStatusResponse:
    links = get_authorized_alert_guardians(db, elder_id=elder_id, require_consent=False)
    consent_ok = is_consent_granted(db, elder_id, ConsentScope.guardian_risk_alerts)

    latest_check = (
        db.query(SafetyCheck)
        .filter(
            SafetyCheck.protection_session_id == protection_session_id,
            SafetyCheck.elder_id == elder_id,
        )
        .order_by(SafetyCheck.requested_at.desc())
        .first()
    )
    active_check_dto = _serialize_check(db, latest_check) if latest_check else None

    latest_alert = (
        db.query(GuardianAlert)
        .filter(
            GuardianAlert.protection_session_id == protection_session_id,
            GuardianAlert.elder_id == elder_id,
        )
        .order_by(GuardianAlert.created_at.desc())
        .first()
    )

    if not links:
        return FamilyStatusResponse(
            protection_session_id=protection_session_id,
            status="no_authorized_guardian",
            authorized_guardian_count=0,
            active_safety_check=active_check_dto,
        )

    if not consent_ok and latest_alert is None:
        return FamilyStatusResponse(
            protection_session_id=protection_session_id,
            status="family_sharing_disabled",
            authorized_guardian_count=len(links),
            active_safety_check=active_check_dto,
        )

    if latest_check and latest_check.state in (
        "requested",
        "elder_responded_safe",
        "elder_responded_need_help",
        "elder_responded_unsure",
    ):
        mapped = (
            "safety_check_requested"
            if latest_check.state == "requested"
            else latest_check.state
        )
        return FamilyStatusResponse(
            protection_session_id=protection_session_id,
            status=mapped,  # type: ignore[arg-type]
            latest_alert_id=latest_alert.id if latest_alert else None,
            authorized_guardian_count=len(links),
            active_safety_check=active_check_dto,
        )

    if latest_alert is not None:
        deliveries = (
            db.query(GuardianAlertDelivery)
            .filter(GuardianAlertDelivery.alert_id == latest_alert.id)
            .all()
        )
        ack_d = next((d for d in deliveries if d.delivery_state == "acknowledged"), None)
        if ack_d is not None:
            g_user = db.query(User).filter(User.id == ack_d.guardian_id).one_or_none()
            return FamilyStatusResponse(
                protection_session_id=protection_session_id,
                status="alert_acknowledged",
                latest_alert_id=latest_alert.id,
                authorized_guardian_count=len(links),
                acknowledged_by_name=g_user.display_name if g_user else "Guardian",
                active_safety_check=active_check_dto,
            )
        if any(d.delivery_state == "delivered" for d in deliveries):
            st = "alert_delivered"
        elif any(d.delivery_state == "sent" for d in deliveries):
            st = "alert_sent"
        else:
            st = "alert_pending"
        return FamilyStatusResponse(
            protection_session_id=protection_session_id,
            status=st,  # type: ignore[arg-type]
            latest_alert_id=latest_alert.id,
            authorized_guardian_count=len(links),
            active_safety_check=active_check_dto,
        )

    return FamilyStatusResponse(
        protection_session_id=protection_session_id,
        status="standby",
        authorized_guardian_count=len(links),
    )
