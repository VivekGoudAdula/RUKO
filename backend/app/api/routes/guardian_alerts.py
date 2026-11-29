"""RUKO API — Guardian alerts, timeline, contact requests, and safety checks."""

from __future__ import annotations

import threading
import time
from collections import deque

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.features import phase3_dependency
from app.database.models.user import User
from app.database.session import get_db
from app.domains.consent.schemas import ConsentScope
from app.domains.consent.service import is_consent_granted
from app.domains.guardians.permissions import GuardianPermission
from app.guardian.alert_service import (
    acknowledge_guardian_alert,
    create_guardian_alert,
    list_guardian_alerts,
)
from app.guardian.authorization import (
    can_guardian_access_alert,
    can_guardian_view_timeline,
    get_authorized_alert_guardians,
    validate_session_owner,
)
from app.guardian.config import MANUAL_ASSISTANCE_COOLDOWN_SECONDS
from app.guardian.delivery_service import serialize_alert
from app.guardian.safety_service import (
    get_session_family_status,
    request_guardian_contact,
    request_safety_check,
    respond_to_safety_check,
)
from app.guardian.schemas import (
    FamilyStatusResponse,
    FamilySupportRequestBody,
    GuardianAlertResponse,
    SafetyCheckRespondRequest,
    SafetyCheckResponse,
    TimelineEventResponse,
)
from app.guardian.timeline_service import list_alert_timeline
from app.security.authorization import (
    AuthenticatedContext,
    get_current_user,
    require_csrf,
    require_elder,
    require_guardian,
)

router = APIRouter(
    tags=["Guardian Alerts"],
    dependencies=[Depends(phase3_dependency("guardian_alerts"))],
)

_MANUAL_LOCK = threading.Lock()
_MANUAL_TIMESTAMPS: dict[str, deque[float]] = {}


@router.get("/guardian/alerts", response_model=list[GuardianAlertResponse])
def get_guardian_alerts(
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[GuardianAlertResponse]:
    if user.role != "guardian":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Guardian role required.")
    response.headers["Cache-Control"] = "no-store"
    return list_guardian_alerts(db, guardian_id=user.id)


@router.get("/guardian/alerts/{alert_id}", response_model=GuardianAlertResponse)
def get_guardian_alert_detail(
    alert_id: str,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GuardianAlertResponse:
    if user.role != "guardian":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Guardian role required.")
    allowed, alert, delivery, link, err = can_guardian_access_alert(
        db,
        guardian_id=user.id,
        alert_id=alert_id,
        required_permission=GuardianPermission.receive_risk_alerts,
    )
    if not allowed or alert is None or delivery is None or link is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")
    response.headers["Cache-Control"] = "no-store"
    full_detail = GuardianPermission.view_incident_summary.value in (link.permissions or [])
    return serialize_alert(db, alert=alert, delivery=delivery, full_detail=full_detail)


@router.post("/guardian/alerts/{alert_id}/acknowledge", response_model=GuardianAlertResponse)
def post_acknowledge_alert(
    alert_id: str,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> GuardianAlertResponse:
    guardian = require_guardian(auth)
    updated, err = acknowledge_guardian_alert(db, guardian_id=guardian.id, alert_id=alert_id)
    if updated is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")
    response.headers["Cache-Control"] = "no-store"
    return updated


@router.get("/guardian/alerts/{alert_id}/timeline", response_model=list[TimelineEventResponse])
def get_guardian_alert_timeline(
    alert_id: str,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TimelineEventResponse]:
    if user.role != "guardian":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Guardian role required.")
    allowed, alert, _, link, err = can_guardian_access_alert(
        db,
        guardian_id=user.id,
        alert_id=alert_id,
        required_permission=GuardianPermission.receive_risk_alerts,
    )
    if not allowed or alert is None or link is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")
    response.headers["Cache-Control"] = "no-store"
    full_detail = can_guardian_view_timeline(db, elder_id=alert.elder_id, link=link)
    return list_alert_timeline(
        db,
        alert_id=alert.id,
        protection_session_id=alert.protection_session_id,
        full_detail=full_detail,
    )


@router.post("/guardian/alerts/{alert_id}/contact")
def post_contact_elder(
    alert_id: str,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict:
    guardian = require_guardian(auth)
    ok, err = request_guardian_contact(db, guardian_id=guardian.id, alert_id=alert_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")
    response.headers["Cache-Control"] = "no-store"
    return {"status": "contact_requested", "alert_id": alert_id}


@router.post("/guardian/alerts/{alert_id}/safety-check", response_model=SafetyCheckResponse)
def post_request_safety_check(
    alert_id: str,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> SafetyCheckResponse:
    guardian = require_guardian(auth)
    check, err = request_safety_check(db, guardian_id=guardian.id, alert_id=alert_id)
    if check is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")
    response.headers["Cache-Control"] = "no-store"
    return check


@router.post("/sessions/{session_id}/request-family-support", response_model=FamilyStatusResponse)
def post_request_family_support(
    session_id: str,
    payload: FamilySupportRequestBody,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> FamilyStatusResponse:
    elder = require_elder(auth)
    ps = validate_session_owner(db, elder_id=elder.id, session_id=session_id)
    if ps is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Protection session not found."
        )

    links = get_authorized_alert_guardians(db, elder_id=elder.id, require_consent=False)
    if not links:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No authorized family guardian is available.",
        )

    consent_ok = is_consent_granted(db, elder.id, ConsentScope.guardian_risk_alerts)
    if not consent_ok and not payload.confirm_one_time_share:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Guardian risk-alert consent is disabled. Confirm one-time sharing to notify family.",
        )

    now = time.monotonic()
    with _MANUAL_LOCK:
        dq = _MANUAL_TIMESTAMPS.setdefault(elder.id, deque())
        while dq and (now - dq[0]) > MANUAL_ASSISTANCE_COOLDOWN_SECONDS:
            dq.popleft()
        if len(dq) >= 2:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Please wait a moment before sending another family assistance request.",
            )
        dq.append(now)

    create_guardian_alert(
        db,
        elder_id=elder.id,
        protection_session_id=session_id,
        call_id=None,
        source_assessment_id=None,
        source_intervention_id=None,
        trigger_type="manual_request",
        severity="high",
        suspected_category="elder_requested_support",
        safe_summary="Elder explicitly requested family assistance.",
        signal_codes=[],
        explanation_codes=["manual_elder_assistance_request"],
        dedup_key=f"manual:{session_id}:{int(now)}",
        require_consent=False,
    )
    response.headers["Cache-Control"] = "no-store"
    return get_session_family_status(db, elder_id=elder.id, protection_session_id=session_id)


@router.get("/sessions/{session_id}/family-status", response_model=FamilyStatusResponse)
def get_family_status(
    session_id: str,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FamilyStatusResponse:
    if user.role != "elder":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Elder role required.")
    ps = validate_session_owner(db, elder_id=user.id, session_id=session_id)
    if ps is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Protection session not found."
        )
    response.headers["Cache-Control"] = "no-store"
    return get_session_family_status(db, elder_id=user.id, protection_session_id=session_id)


@router.post("/safety-checks/{check_id}/respond", response_model=SafetyCheckResponse)
def post_respond_safety_check(
    check_id: str,
    payload: SafetyCheckRespondRequest,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> SafetyCheckResponse:
    elder = require_elder(auth)
    updated, err = respond_to_safety_check(
        db,
        elder_id=elder.id,
        check_id=check_id,
        choice=payload.response,
    )
    if updated is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")
    response.headers["Cache-Control"] = "no-store"
    return updated
