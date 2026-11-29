"""RUKO Guardian — Orchestration engine subscribing to Sense & Interrupt events."""

from __future__ import annotations

import threading

from app.core.features import is_phase3_enabled
from app.database.models.protection_session import ProtectionSession
from app.database.session import get_session_factory
from app.guardian.alert_service import create_guardian_alert
from app.guardian.delivery_service import cancel_active_alerts_for_elder
from app.guardian.timeline_service import record_timeline_event
from app.interrupt.events import InterruptEvent, interrupt_events
from app.sense.authorization import is_monitoring_authorized
from app.sense.events import RiskEvent, sense_events
from app.sense.schemas import RiskLevel


class RukoGuardianEngine:
    """
    Consumes Module 05 RiskEvents and Module 06 InterruptEvents,
    revalidates current DB consent & permissions, and creates guardian alerts.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._unsub_sense = None
        self._unsub_interrupt = None

    def start(self) -> None:
        if not is_phase3_enabled():
            return
        with self._lock:
            if self._unsub_sense is None:
                self._unsub_sense = sense_events.subscribe(self._on_risk_event)
            if self._unsub_interrupt is None:
                self._unsub_interrupt = interrupt_events.subscribe(self._on_interrupt_event)

    def stop(self) -> None:
        with self._lock:
            if self._unsub_sense is not None:
                self._unsub_sense()
                self._unsub_sense = None
            if self._unsub_interrupt is not None:
                self._unsub_interrupt()
                self._unsub_interrupt = None

    def _on_risk_event(self, event: RiskEvent) -> None:
        if not is_phase3_enabled():
            return
        assessment = event.assessment
        if assessment.risk_level != RiskLevel.HIGH or not assessment.signals:
            return

        ps_id = assessment.protection_session_id
        db = get_session_factory()()
        try:
            authorized, _, _ = is_monitoring_authorized(db, protection_session_id=ps_id)
            if not authorized:
                return
            ps = db.query(ProtectionSession).filter(ProtectionSession.id == ps_id).one_or_none()
            if ps is None:
                return

            record_timeline_event(
                db,
                protection_session_id=ps_id,
                elder_id=ps.owner_id,
                event_type="sense.risk_escalated",
                summary_code="high_risk_signals_detected",
                detail_code=assessment.suspected_category,
            )
            create_guardian_alert(
                db,
                elder_id=ps.owner_id,
                protection_session_id=ps_id,
                call_id=assessment.call_id,
                source_assessment_id=assessment.assessment_id,
                source_intervention_id=None,
                trigger_type="risk_escalation",
                severity="high",
                suspected_category=assessment.suspected_category,
                safe_summary=(
                    "Possible coercive or financial pressure detected during active monitoring. "
                    "Caller identity is not verified."
                ),
                signal_codes=[s.value for s in assessment.signals],
                explanation_codes=assessment.explanation_codes,
                dedup_key=assessment.dedup_key,
                require_consent=True,
            )
        finally:
            db.close()

    def _on_interrupt_event(self, event: InterruptEvent) -> None:
        if not is_phase3_enabled():
            return
        ps_id = event.protection_session_id
        if event.event_type not in (
            "intervention.requested",
            "intervention.completed",
            "intervention.failed",
            "intervention.support_recommended",
        ):
            return

        db = get_session_factory()()
        try:
            ps = db.query(ProtectionSession).filter(ProtectionSession.id == ps_id).one_or_none()
            if ps is None:
                return

            if event.event_type == "intervention.support_recommended":
                create_guardian_alert(
                    db,
                    elder_id=ps.owner_id,
                    protection_session_id=ps_id,
                    call_id=event.payload.get("call_id"),
                    source_assessment_id=None,
                    source_intervention_id=event.payload.get("intervention_id"),
                    trigger_type="support_recommended",
                    severity=str(event.payload.get("severity") or "high"),
                    suspected_category="persistent_high_risk",
                    safe_summary="Persistent high-risk signs detected; trusted family support recommended.",
                    signal_codes=[],
                    explanation_codes=list(event.payload.get("explanation_codes") or []),
                    dedup_key=f"support_recommended:{ps_id}",
                    require_consent=True,
                )
            else:
                record_timeline_event(
                    db,
                    protection_session_id=ps_id,
                    elder_id=ps.owner_id,
                    event_type=event.event_type,
                    summary_code=event.event_type.replace(".", "_"),
                    detail_code=str(
                        event.payload.get("message_id") or event.payload.get("reason") or ""
                    ),
                )
                db.commit()
        finally:
            db.close()

    def handle_consent_or_link_revoked(self, elder_id: str, reason: str) -> None:
        db = get_session_factory()()
        try:
            cancel_active_alerts_for_elder(db, elder_id=elder_id, reason=reason)
        finally:
            db.close()


guardian_engine = RukoGuardianEngine()
