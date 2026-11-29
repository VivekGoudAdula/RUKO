"""RUKO Rescue — Elder ownership and permission-scoped guardian read checks."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.database.models.incident import Incident
from app.database.models.protection_session import ProtectionSession
from app.domains.consent.schemas import ConsentScope
from app.domains.consent.service import is_consent_granted
from app.domains.guardians.permissions import GuardianPermission
from app.guardian.authorization import get_active_guardian_link_for_pair


def can_access_incident(
    db: Session,
    *,
    user_id: str,
    user_role: str,
    incident: Incident,
    require_write: bool = False,
) -> tuple[bool, str | None]:
    """
    Elder owner has full read/write/review/export/delete rights.
    Guardians have read-only summary access ONLY when active link holds
    view_incident_summary and elder has granted guardian_incident_summary consent.
    """
    if incident.elder_id == user_id:
        return True, None

    if require_write or user_role != "guardian":
        return False, "Only the incident owner can perform this action."

    link = get_active_guardian_link_for_pair(
        db, elder_id=incident.elder_id, guardian_id=user_id
    )
    if link is None:
        return False, "Not authorized to access this incident."
    if GuardianPermission.view_incident_summary.value not in (link.permissions or []):
        return False, "Missing view_incident_summary permission."
    if not is_consent_granted(db, incident.elder_id, ConsentScope.guardian_incident_summary):
        return False, "Guardian incident summary consent is not granted."
    return True, None


def can_create_incident_for_session(
    db: Session,
    *,
    user_id: str,
    user_role: str,
    protection_session_id: str,
) -> tuple[bool, ProtectionSession | None, str | None]:
    ps = (
        db.query(ProtectionSession)
        .filter(ProtectionSession.id == protection_session_id)
        .one_or_none()
    )
    if ps is None:
        return False, None, "Protection session not found."

    if ps.owner_id == user_id:
        return True, ps, None

    if user_role == "guardian":
        link = get_active_guardian_link_for_pair(
            db, elder_id=ps.owner_id, guardian_id=user_id
        )
        if (
            link is not None
            and GuardianPermission.view_incident_summary.value in (link.permissions or [])
            and is_consent_granted(db, ps.owner_id, ConsentScope.guardian_incident_summary)
        ):
            return True, ps, None

    return False, ps, "Not authorized to prepare an incident report for this session."
