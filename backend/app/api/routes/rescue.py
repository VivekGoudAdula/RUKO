"""RUKO API — Incident preparation, evidence review, complaint draft, and PDF export."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.database.models.incident import Incident, IncidentEvidence, IncidentReport
from app.database.models.user import User
from app.database.session import get_db
from app.rescue.authorization import can_access_incident, can_create_incident_for_session
from app.rescue.incident_service import (
    create_or_get_incident,
    list_incident_evidence,
    list_incidents_for_elder,
    mark_report_reviewed,
    patch_incident_evidence,
    regenerate_complaint,
    serialize_incident,
    update_incident_report,
)
from app.rescue.pdf_service import generate_incident_pdf_bytes
from app.rescue.reporting_guidance import get_reporting_guidance
from app.rescue.schemas import (
    EvidencePatchRequest,
    IncidentCreateRequest,
    IncidentEvidenceResponse,
    IncidentPatchRequest,
    IncidentResponse,
    ReportingGuidanceResponse,
    ReportReviewRequest,
)
from app.rescue.timeline_service import build_incident_chronology
from app.security.authorization import AuthenticatedContext, get_current_user, require_csrf
from app.utils.timestamps import utcnow

router = APIRouter(tags=["Rescue"])


def _get_incident_or_404(db: Session, incident_id: str) -> Incident:
    inc = db.query(Incident).filter(Incident.id == incident_id).one_or_none()
    if inc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    return inc


@router.get("/rescue/status", response_model=ReportingGuidanceResponse)
def get_rescue_status(
    response: Response,
    _user: User = Depends(get_current_user),
) -> ReportingGuidanceResponse:
    response.headers["Cache-Control"] = "no-store"
    return get_reporting_guidance()


@router.get("/incidents", response_model=list[IncidentResponse])
def list_incidents(
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[IncidentResponse]:
    if user.role != "elder":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Elder role required.")
    response.headers["Cache-Control"] = "no-store"
    return list_incidents_for_elder(db, elder_id=user.id)


@router.post("/incidents", response_model=IncidentResponse, status_code=201)
def create_incident(
    payload: IncidentCreateRequest,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> IncidentResponse:
    ok, ps, err = can_create_incident_for_session(
        db,
        user_id=auth.user.id,
        user_role=auth.user.role,
        protection_session_id=payload.protection_session_id,
    )
    if not ok or ps is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")
    inc = create_or_get_incident(db, ps=ps, source_mode=payload.source_mode)
    response.headers["Cache-Control"] = "no-store"
    return serialize_incident(db, inc)


@router.get("/incidents/{incident_id}", response_model=IncidentResponse)
def get_incident(
    incident_id: str,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncidentResponse:
    inc = _get_incident_or_404(db, incident_id)
    ok, err = can_access_incident(db, user_id=user.id, user_role=user.role, incident=inc)
    if not ok:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")
    response.headers["Cache-Control"] = "no-store"
    return serialize_incident(db, inc)


@router.patch("/incidents/{incident_id}", response_model=IncidentResponse)
def patch_incident(
    incident_id: str,
    payload: IncidentPatchRequest,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> IncidentResponse:
    inc = _get_incident_or_404(db, incident_id)
    ok, err = can_access_incident(
        db, user_id=auth.user.id, user_role=auth.user.role, incident=inc, require_write=True
    )
    if not ok:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")
    response.headers["Cache-Control"] = "no-store"
    return update_incident_report(db, incident=inc, payload=payload)


@router.get("/incidents/{incident_id}/evidence", response_model=list[IncidentEvidenceResponse])
def get_evidence(
    incident_id: str,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[IncidentEvidenceResponse]:
    inc = _get_incident_or_404(db, incident_id)
    ok, err = can_access_incident(
        db, user_id=user.id, user_role=user.role, incident=inc, require_write=True
    )
    if not ok:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")
    response.headers["Cache-Control"] = "no-store"
    return list_incident_evidence(db, incident_id=inc.id)


@router.patch("/incidents/{incident_id}/evidence", response_model=list[IncidentEvidenceResponse])
def update_evidence(
    incident_id: str,
    payload: EvidencePatchRequest,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> list[IncidentEvidenceResponse]:
    inc = _get_incident_or_404(db, incident_id)
    ok, err = can_access_incident(
        db, user_id=auth.user.id, user_role=auth.user.role, incident=inc, require_write=True
    )
    if not ok:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")
    response.headers["Cache-Control"] = "no-store"
    return patch_incident_evidence(db, incident=inc, payload=payload)


@router.post("/incidents/{incident_id}/generate", response_model=IncidentResponse)
def post_generate_complaint(
    incident_id: str,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> IncidentResponse:
    inc = _get_incident_or_404(db, incident_id)
    ok, err = can_access_incident(
        db, user_id=auth.user.id, user_role=auth.user.role, incident=inc, require_write=True
    )
    if not ok:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")
    response.headers["Cache-Control"] = "no-store"
    return regenerate_complaint(db, incident=inc)


@router.post("/incidents/{incident_id}/review", response_model=IncidentResponse)
def post_review_report(
    incident_id: str,
    payload: ReportReviewRequest,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> IncidentResponse:
    inc = _get_incident_or_404(db, incident_id)
    ok, err = can_access_incident(
        db, user_id=auth.user.id, user_role=auth.user.role, incident=inc, require_write=True
    )
    if not ok:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")
    if not payload.confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Confirmation required."
        )
    response.headers["Cache-Control"] = "no-store"
    return mark_report_reviewed(db, incident=inc)


@router.get("/incidents/{incident_id}/report.pdf")
def export_report_pdf(
    incident_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    inc = _get_incident_or_404(db, incident_id)
    ok, err = can_access_incident(
        db, user_id=user.id, user_role=user.role, incident=inc, require_write=True
    )
    if not ok:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")

    report = db.query(IncidentReport).filter(IncidentReport.incident_id == inc.id).one()
    evidence = (
        db.query(IncidentEvidence)
        .filter(IncidentEvidence.incident_id == inc.id)
        .order_by(IncidentEvidence.occurred_at.asc())
        .all()
    )
    chronology = build_incident_chronology(db, incident=inc)
    pdf_bytes = generate_incident_pdf_bytes(
        incident=inc,
        report=report,
        evidence_items=evidence,
        chronology=chronology,
    )
    report.last_exported_at = utcnow()
    inc.lifecycle_state = "exported"
    db.commit()

    safe_id = "".join(ch for ch in inc.id if ch.isalnum() or ch == "-")[:36]
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="ruko-incident-{safe_id}.pdf"',
            "Cache-Control": "no-store, private",
        },
    )


@router.get("/incidents/{incident_id}/evidence.txt")
def export_evidence_utf8(
    incident_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Authorized UTF-8 evidence export preserving full Indic-script excerpts."""
    inc = _get_incident_or_404(db, incident_id)
    ok, err = can_access_incident(
        db, user_id=user.id, user_role=user.role, incident=inc, require_write=True
    )
    if not ok:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")

    evidence = (
        db.query(IncidentEvidence)
        .filter(IncidentEvidence.incident_id == inc.id, IncidentEvidence.included.is_(True))
        .order_by(IncidentEvidence.occurred_at.asc())
        .all()
    )
    lines = [
        f"RUKO UTF-8 Redacted Evidence Attachment — Incident {inc.id}",
        "=" * 64,
    ]
    for ev in evidence:
        lines.append(
            f"[{ev.occurred_at.isoformat()}] ({ev.evidence_type} | {ev.speaker_attribution} | "
            f"{ev.signal_category}) {ev.redacted_content}"
        )
    if not evidence:
        lines.append("No retained evidence excerpts selected.")

    safe_id = "".join(ch for ch in inc.id if ch.isalnum() or ch == "-")[:36]
    return Response(
        content="\n".join(lines).encode("utf-8"),
        media_type="text/plain; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="ruko-evidence-{safe_id}.txt"',
            "Cache-Control": "no-store, private",
        },
    )


@router.delete("/incidents/{incident_id}")
def delete_incident(
    incident_id: str,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict:
    inc = _get_incident_or_404(db, incident_id)
    ok, err = can_access_incident(
        db, user_id=auth.user.id, user_role=auth.user.role, incident=inc, require_write=True
    )
    if not ok:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")
    db.delete(inc)
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return {"status": "deleted", "incident_id": incident_id}
