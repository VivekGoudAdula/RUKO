"""RUKO API — Consent management routes (/api/consents/*)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.database.models.user import User
from app.database.session import get_db
from app.domains.consent.schemas import (
    ConsentHistoryResponse,
    ConsentListResponse,
    ConsentScope,
    ConsentUpdateRequest,
    EffectiveConsentItem,
)
from app.domains.consent.service import (
    get_consent_history,
    get_effective_consents,
    set_consent,
)
from app.security.authorization import (
    AuthenticatedContext,
    get_current_user,
    require_csrf,
)

router = APIRouter(prefix="/consents", tags=["Consent"])


@router.get("", response_model=ConsentListResponse)
def get_consents(
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConsentListResponse:
    """Return effective consent preferences for the authenticated user."""
    response.headers["Cache-Control"] = "no-store"
    return ConsentListResponse(consents=get_effective_consents(db, user.id))


@router.patch("/{scope}", response_model=EffectiveConsentItem)
def patch_consent(
    scope: ConsentScope,
    payload: ConsentUpdateRequest,
    request: Request,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> EffectiveConsentItem:
    """Grant or revoke a specific consent scope for the authenticated user."""
    updated = set_consent(
        db,
        user_id=auth.user.id,
        scope=scope,
        granted=payload.granted,
        policy_version=payload.policy_version,
        request_id=getattr(request.state, "request_id", None),
    )
    if scope == ConsentScope.protection_monitoring and not payload.granted:
        from app.database.models.protection_session import ProtectionSession
        from app.interrupt.engine import interrupt_engine
        from app.sense.engine import sense_engine
        from app.takeover.engine import takeover_engine

        active = (
            db.query(ProtectionSession.id)
            .filter(
                ProtectionSession.owner_id == auth.user.id,
                ProtectionSession.status.in_(("created", "ready")),
            )
            .all()
        )
        for (ps_id,) in active:
            sense_engine.clear_session_state(ps_id)
            interrupt_engine.clear_session(ps_id)
            takeover_engine.clear_for_protection_session(ps_id, reason="consent_revoked")
    if scope == ConsentScope.guardian_risk_alerts and not payload.granted:
        from app.guardian.engine import guardian_engine

        guardian_engine.handle_consent_or_link_revoked(auth.user.id, "guardian_risk_alerts_revoked")
    if scope == ConsentScope.incident_evidence_retention and not payload.granted:
        from app.rescue.incident_service import purge_evidence_for_elder

        purge_evidence_for_elder(db, elder_id=auth.user.id)
    response.headers["Cache-Control"] = "no-store"
    return updated


@router.get("/history", response_model=ConsentHistoryResponse)
def list_consent_history(
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConsentHistoryResponse:
    """Return auditable consent history for the authenticated user."""
    response.headers["Cache-Control"] = "no-store"
    return ConsentHistoryResponse(history=get_consent_history(db, user.id))
