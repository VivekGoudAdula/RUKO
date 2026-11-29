"""RUKO Guardian — Live authorization, consent, and permission revalidation."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.database.models.guardian_alert import GuardianAlert, GuardianAlertDelivery
from app.database.models.guardian_link import GuardianLink
from app.database.models.protection_session import ProtectionSession
from app.domains.consent.schemas import ConsentScope
from app.domains.consent.service import is_consent_granted
from app.domains.guardians.permissions import GuardianPermission


def get_authorized_alert_guardians(
    db: Session,
    *,
    elder_id: str,
    require_consent: bool = True,
) -> list[GuardianLink]:
    """
    Return active guardian links ordered by approval time (primary first)
    that hold receive_risk_alerts permission and (if required) elder consent.
    """
    if require_consent and not is_consent_granted(db, elder_id, ConsentScope.guardian_risk_alerts):
        return []

    links = (
        db.query(GuardianLink)
        .filter(GuardianLink.elder_id == elder_id, GuardianLink.status == "active")
        .order_by(GuardianLink.approved_at.asc(), GuardianLink.requested_at.asc())
        .all()
    )
    return [
        link
        for link in links
        if GuardianPermission.receive_risk_alerts.value in (link.permissions or [])
    ]


def get_active_guardian_link_for_pair(
    db: Session,
    *,
    elder_id: str,
    guardian_id: str,
) -> GuardianLink | None:
    return (
        db.query(GuardianLink)
        .filter(
            GuardianLink.elder_id == elder_id,
            GuardianLink.guardian_id == guardian_id,
            GuardianLink.status == "active",
        )
        .one_or_none()
    )


def can_guardian_access_alert(
    db: Session,
    *,
    guardian_id: str,
    alert_id: str,
    required_permission: GuardianPermission = GuardianPermission.receive_risk_alerts,
) -> tuple[
    bool, GuardianAlert | None, GuardianAlertDelivery | None, GuardianLink | None, str | None
]:
    """
    Revalidate that the alert exists, a delivery record is assigned to this guardian,
    the elder-guardian link is still active, and the required permission holds.
    """
    alert = db.query(GuardianAlert).filter(GuardianAlert.id == alert_id).one_or_none()
    if alert is None:
        return False, None, None, None, "Alert not found."

    delivery = (
        db.query(GuardianAlertDelivery)
        .filter(
            GuardianAlertDelivery.alert_id == alert_id,
            GuardianAlertDelivery.guardian_id == guardian_id,
        )
        .one_or_none()
    )
    if delivery is None:
        return False, alert, None, None, "Alert is not assigned to this guardian."

    link = get_active_guardian_link_for_pair(db, elder_id=alert.elder_id, guardian_id=guardian_id)
    if link is None:
        return False, alert, delivery, None, "Guardian relationship is not active."

    if required_permission.value not in (link.permissions or []):
        return False, alert, delivery, link, f"Missing permission: {required_permission.value}."

    # For automated risk alerts, also revalidate current risk-alert consent;
    # manual one-time requests remain accessible to the assigned guardian while active.
    if alert.trigger_type != "manual_request" and not is_consent_granted(
        db, alert.elder_id, ConsentScope.guardian_risk_alerts
    ):
        return False, alert, delivery, link, "Guardian risk alert consent has been revoked."

    return True, alert, delivery, link, None


def can_guardian_view_timeline(db: Session, *, elder_id: str, link: GuardianLink) -> bool:
    """Detailed timeline requires both view_incident_summary permission and consent."""
    return GuardianPermission.view_incident_summary.value in (
        link.permissions or []
    ) and is_consent_granted(db, elder_id, ConsentScope.guardian_incident_summary)


def validate_session_owner(
    db: Session, *, elder_id: str, session_id: str
) -> ProtectionSession | None:
    return (
        db.query(ProtectionSession)
        .filter(ProtectionSession.id == session_id, ProtectionSession.owner_id == elder_id)
        .one_or_none()
    )
