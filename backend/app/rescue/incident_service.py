"""RUKO Rescue — Incident creation, review workflow, and deletion service."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.database.models.incident import Incident, IncidentEvidence, IncidentReport
from app.database.models.protection_session import ProtectionSession
from app.database.models.user import User
from app.domains.consent.schemas import ConsentScope
from app.domains.consent.service import is_consent_granted
from app.rescue.complaint_generator import generate_complaint_narrative
from app.rescue.config import MAX_INCIDENTS_LIST
from app.rescue.evidence_collector import evidence_collector
from app.rescue.redaction import redact_sensitive_text
from app.rescue.schemas import (
    EvidencePatchRequest,
    IncidentEvidenceResponse,
    IncidentPatchRequest,
    IncidentReportResponse,
    IncidentResponse,
)
from app.utils.timestamps import utcnow


def _serialize_report(report: IncidentReport) -> IncidentReportResponse:
    return IncidentReportResponse(
        id=report.id,
        incident_id=report.incident_id,
        complainant_name=report.complainant_name,
        contact_details=report.contact_details,
        location_city_state=report.location_city_state,
        caller_claimed_identity=report.caller_claimed_identity,
        caller_phone_manual=report.caller_phone_manual,
        user_description=report.user_description,
        money_requested=report.money_requested,  # type: ignore[arg-type]
        money_transferred=report.money_transferred,  # type: ignore[arg-type]
        confirmed_loss_amount=report.confirmed_loss_amount,
        transaction_reference=report.transaction_reference,
        official_ack_number=report.official_ack_number,
        additional_notes=report.additional_notes,
        complaint_narrative=report.complaint_narrative,
        report_version=report.report_version,
        review_status=report.review_status,  # type: ignore[arg-type]
        reviewed_at=report.reviewed_at,
        last_exported_at=report.last_exported_at,
        updated_at=report.updated_at,
    )


def serialize_incident(db: Session, incident: Incident) -> IncidentResponse:
    report = (
        db.query(IncidentReport).filter(IncidentReport.incident_id == incident.id).one_or_none()
    )
    return IncidentResponse(
        id=incident.id,
        elder_id=incident.elder_id,
        protection_session_id=incident.protection_session_id,
        call_id=incident.call_id,
        incident_category=incident.incident_category,
        peak_risk_score=incident.peak_risk_score,
        peak_risk_level=incident.peak_risk_level,
        source_mode=incident.source_mode,
        lifecycle_state=incident.lifecycle_state,  # type: ignore[arg-type]
        signal_codes=list(incident.signal_codes or []),
        protective_actions=list(incident.protective_actions or []),
        caller_identity_verified=incident.caller_identity_verified,
        started_at=incident.started_at,
        ended_at=incident.ended_at,
        created_at=incident.created_at,
        updated_at=incident.updated_at,
        report=_serialize_report(report) if report else None,
    )


def create_or_get_incident(
    db: Session,
    *,
    ps: ProtectionSession,
    source_mode: str = "webrtc",
) -> Incident:
    existing = (
        db.query(Incident)
        .filter(Incident.protection_session_id == ps.id)
        .one_or_none()
    )
    if existing is not None:
        return existing

    buf = evidence_collector.snapshot_buffer(ps.id)
    elder = db.query(User).filter(User.id == ps.owner_id).one_or_none()
    retention_ok = is_consent_granted(db, ps.owner_id, ConsentScope.incident_evidence_retention)

    incident = Incident(
        elder_id=ps.owner_id,
        protection_session_id=ps.id,
        call_id=buf.call_id if buf else None,
        incident_category=buf.incident_category if buf else "none",
        peak_risk_score=buf.peak_risk_score if buf else 0,
        peak_risk_level=buf.peak_risk_level if buf else "low",
        source_mode=buf.source_mode if buf else source_mode,
        lifecycle_state="draft",
        signal_codes=sorted(buf.signal_codes) if buf else [],
        protective_actions=list(buf.protective_actions) if buf else [],
        caller_identity_verified=False,
        started_at=ps.created_at,
        ended_at=ps.ended_at,
    )
    db.add(incident)
    db.flush()

    if retention_ok and buf is not None:
        for ev in buf.evidence:
            db.add(
                IncidentEvidence(
                    incident_id=incident.id,
                    source_event_id=ev.source_event_id,
                    evidence_type=ev.evidence_type,
                    redacted_content=redact_sensitive_text(ev.redacted_content),
                    signal_category=ev.signal_category,
                    speaker_attribution=ev.speaker_attribution,
                    recognition_uncertainty=ev.recognition_uncertainty,
                    included=True,
                    occurred_at=ev.occurred_at,
                )
            )

    report = IncidentReport(
        incident_id=incident.id,
        complainant_name=elder.display_name if elder else "",
        contact_details="Not provided",
        location_city_state="Not provided",
        caller_claimed_identity="Unknown",
        caller_phone_manual="Not provided",
        user_description="",
        money_requested="unknown",
        money_transferred="unknown",
        confirmed_loss_amount="Unknown",
        transaction_reference="Not provided",
        official_ack_number="Not provided",
        additional_notes="",
        report_version=1,
        review_status="draft",
    )
    report.complaint_narrative = generate_complaint_narrative(incident=incident, report=report)
    db.add(report)
    db.commit()
    db.refresh(incident)
    return incident


def list_incidents_for_elder(db: Session, *, elder_id: str) -> list[IncidentResponse]:
    rows = (
        db.query(Incident)
        .filter(Incident.elder_id == elder_id)
        .order_by(Incident.created_at.desc())
        .limit(MAX_INCIDENTS_LIST)
        .all()
    )
    return [serialize_incident(db, inc) for inc in rows]


def update_incident_report(
    db: Session, *, incident: Incident, payload: IncidentPatchRequest
) -> IncidentResponse:
    report = (
        db.query(IncidentReport).filter(IncidentReport.incident_id == incident.id).one()
    )
    data = payload.model_dump(exclude_none=True)
    for field, val in data.items():
        if isinstance(val, str):
            val = redact_sensitive_text(val)
        setattr(report, field, val)

    # Any edit invalidates prior review approval until re-confirmed.
    report.review_status = "draft"
    report.reviewed_at = None
    report.report_version += 1
    incident.lifecycle_state = "review_required"
    db.commit()
    db.refresh(incident)
    return serialize_incident(db, incident)


def list_incident_evidence(db: Session, *, incident_id: str) -> list[IncidentEvidenceResponse]:
    rows = (
        db.query(IncidentEvidence)
        .filter(IncidentEvidence.incident_id == incident_id)
        .order_by(IncidentEvidence.occurred_at.asc())
        .all()
    )
    return [
        IncidentEvidenceResponse(
            id=r.id,
            incident_id=r.incident_id,
            source_event_id=r.source_event_id,
            evidence_type=r.evidence_type,  # type: ignore[arg-type]
            redacted_content=r.redacted_content,
            signal_category=r.signal_category,
            speaker_attribution=r.speaker_attribution,
            recognition_uncertainty=r.recognition_uncertainty,
            included=r.included,
            occurred_at=r.occurred_at,
        )
        for r in rows
    ]


def patch_incident_evidence(
    db: Session, *, incident: Incident, payload: EvidencePatchRequest
) -> list[IncidentEvidenceResponse]:
    for upd in payload.updates:
        row = (
            db.query(IncidentEvidence)
            .filter(
                IncidentEvidence.id == upd.evidence_id,
                IncidentEvidence.incident_id == incident.id,
            )
            .one_or_none()
        )
        if row is None:
            continue
        if upd.included is not None:
            row.included = upd.included
        if upd.redacted_content is not None:
            row.redacted_content = redact_sensitive_text(upd.redacted_content)
    db.commit()
    return list_incident_evidence(db, incident_id=incident.id)


def regenerate_complaint(db: Session, *, incident: Incident) -> IncidentResponse:
    report = (
        db.query(IncidentReport).filter(IncidentReport.incident_id == incident.id).one()
    )
    report.complaint_narrative = generate_complaint_narrative(incident=incident, report=report)
    report.review_status = "draft"
    report.reviewed_at = None
    report.report_version += 1
    incident.lifecycle_state = "review_required"
    db.commit()
    db.refresh(incident)
    return serialize_incident(db, incident)


def mark_report_reviewed(db: Session, *, incident: Incident) -> IncidentResponse:
    report = (
        db.query(IncidentReport).filter(IncidentReport.incident_id == incident.id).one()
    )
    report.review_status = "reviewed"
    report.reviewed_at = utcnow()
    incident.lifecycle_state = "reviewed"
    db.commit()
    db.refresh(incident)
    return serialize_incident(db, incident)


def purge_evidence_for_elder(db: Session, *, elder_id: str) -> None:
    """Clear buffered and persisted evidence when retention consent is revoked."""
    sessions = db.query(ProtectionSession.id).filter(ProtectionSession.owner_id == elder_id).all()
    for (ps_id,) in sessions:
        evidence_collector.clear_session_evidence(ps_id)
    incidents = db.query(Incident.id).filter(Incident.elder_id == elder_id).all()
    for (inc_id,) in incidents:
        db.query(IncidentEvidence).filter(IncidentEvidence.incident_id == inc_id).delete()
    db.commit()
