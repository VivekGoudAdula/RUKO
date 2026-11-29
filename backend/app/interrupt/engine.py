"""RUKO Interrupt — Orchestration engine subscribing to Module 05 Sense events."""

from __future__ import annotations

import threading
import time
import uuid

from app.database.session import get_session_factory
from app.interrupt.events import InterruptEvent, interrupt_events
from app.interrupt.message_library import get_warning_message, normalize_warning_locale
from app.interrupt.policy import evaluate_intervention_policy
from app.interrupt.scheduler import should_schedule_intervention
from app.interrupt.schemas import (
    InterventionClientEvent,
    InterventionRequest,
    InterventionSessionSnapshot,
    InterventionState,
)
from app.interrupt.state_machine import intervention_registry
from app.sense.authorization import is_monitoring_authorized, session_lifecycle
from app.sense.events import RiskEvent, sense_events
from app.sense.schemas import RiskLevel


class RukoInterruptEngine:
    """
    Consumes Module 05 RiskEvents, validates live authorization & generation,
    applies policy + deduplication, and emits typed intervention events.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._unsub_sense = None

    def start(self) -> None:
        with self._lock:
            if self._unsub_sense is not None:
                return
            self._unsub_sense = sense_events.subscribe(self._on_risk_event)

    def stop(self) -> None:
        with self._lock:
            if self._unsub_sense is not None:
                self._unsub_sense()
                self._unsub_sense = None

    def clear_session(self, protection_session_id: str, *, cancel_active: bool = True) -> None:
        new_gen = session_lifecycle.current_generation(protection_session_id)
        prev = intervention_registry.get_snapshot(protection_session_id)
        active = prev.active_intervention if prev else None
        intervention_registry.stop_and_clear(protection_session_id, new_generation=new_gen)
        if cancel_active and active is not None:
            interrupt_events.publish(
                InterruptEvent(
                    event_type="intervention.cancelled",
                    protection_session_id=protection_session_id,
                    payload={
                        "intervention_id": active.intervention_id,
                        "protection_session_id": protection_session_id,
                        "session_generation": new_gen,
                        "reason": "monitoring_stopped_or_revoked",
                    },
                    authorized=False,
                )
            )

    def get_snapshot(self, protection_session_id: str) -> InterventionSessionSnapshot:
        gen = session_lifecycle.current_generation(protection_session_id)
        data = intervention_registry.get_or_create(protection_session_id, generation=gen)
        return InterventionSessionSnapshot(
            protection_session_id=protection_session_id,
            state=data.state,
            session_generation=data.session_generation,
            spoken_warnings_enabled=data.spoken_warnings_enabled,
            preferred_warning_language=data.preferred_warning_language,
            active_intervention=data.active_intervention,
            support_recommended=data.support_recommended,
            playback_status=data.playback_status,  # type: ignore[arg-type]
        )

    def _on_risk_event(self, event: RiskEvent) -> None:
        self.handle_risk_event(event)

    def handle_risk_event(self, event: RiskEvent) -> InterventionRequest | None:
        assessment = event.assessment
        ps_id = assessment.protection_session_id
        current_gen = session_lifecycle.current_generation(ps_id)

        # Always re-check live DB authorization & consent (never trust stale event flags).
        db = get_session_factory()()
        try:
            authorized, owner_locale, _ = is_monitoring_authorized(db, protection_session_id=ps_id)
        finally:
            db.close()

        if not authorized:
            self.clear_session(ps_id)
            return None

        session = intervention_registry.get_or_create(
            ps_id,
            generation=current_gen,
            locale=normalize_warning_locale(assessment.preferred_warning_language or owner_locale),
        )
        if session.state == InterventionState.STOPPED:
            return None

        # Hysteresis: preserve previous high-risk context across brief silences/low segments.
        prev_high = session.last_high_risk_at_mono > 0.0
        if assessment.risk_level == RiskLevel.HIGH:
            intervention_registry.record_high_risk_seen(ps_id)
            if session.state in (
                InterventionState.MONITORING,
                InterventionState.CAUTION,
                InterventionState.INTERVENTION_ACKNOWLEDGED,
            ):
                intervention_registry.transition(
                    ps_id, InterventionState.HIGH_RISK, expected_generation=current_gen
                )
        elif assessment.risk_level == RiskLevel.ELEVATED:
            if not prev_high:
                intervention_registry.transition(
                    ps_id, InterventionState.CAUTION, expected_generation=current_gen
                )
        elif assessment.risk_level == RiskLevel.LOW:
            session.consecutive_low_count += 1
            if not prev_high and session.consecutive_low_count >= 3:
                intervention_registry.transition(
                    ps_id, InterventionState.MONITORING, expected_generation=current_gen
                )
        elif assessment.risk_level == RiskLevel.UNAVAILABLE:
            intervention_registry.transition(
                ps_id, InterventionState.MONITORING_UNAVAILABLE, expected_generation=current_gen
            )

        decision = evaluate_intervention_policy(
            assessment,
            previous_high_risk=prev_high,
            auto_warning_count=session.auto_warning_count,
        )
        if not decision.should_intervene or decision.message_id is None:
            return None

        scheduled, _reason = should_schedule_intervention(
            session,
            severity=decision.severity,
            dedup_key=assessment.dedup_key,
            message_id=decision.message_id,
        )
        if not scheduled:
            return None

        # Re-verify generation before publishing.
        if session_lifecycle.current_generation(ps_id) != current_gen:
            return None

        msg = get_warning_message(decision.message_id, session.preferred_warning_language)
        req = InterventionRequest(
            intervention_id=str(uuid.uuid4()),
            assessment_id=assessment.assessment_id,
            protection_session_id=ps_id,
            call_id=assessment.call_id,
            session_generation=current_gen,
            severity=decision.severity,
            message_id=msg.message_id,
            locale=msg.locale,
            recommended_action=decision.recommended_action,
            priority=decision.priority,
            dedup_key=assessment.dedup_key,
            title=msg.title,
            instruction=msg.instruction,
            spoken_text=msg.spoken_text,
            audio_url=msg.audio_url,
            explanation_codes=assessment.explanation_codes,
            state=InterventionState.INTERVENTION_PENDING,
            created_at_ms=int(time.time() * 1000),
        )
        session.active_intervention = req
        intervention_registry.transition(
            ps_id, InterventionState.INTERVENTION_PENDING, expected_generation=current_gen
        )

        interrupt_events.publish(
            InterruptEvent(
                event_type="intervention.requested",
                protection_session_id=ps_id,
                payload=req.model_dump(mode="json"),
                authorized=True,
            )
        )

        if decision.recommend_support and not session.support_recommended:
            session.support_recommended = True
            intervention_registry.transition(
                ps_id, InterventionState.SUPPORT_RECOMMENDED, expected_generation=current_gen
            )
            interrupt_events.publish(
                InterruptEvent(
                    event_type="intervention.support_recommended",
                    protection_session_id=ps_id,
                    payload={
                        "intervention_id": req.intervention_id,
                        "protection_session_id": ps_id,
                        "call_id": assessment.call_id,
                        "explanation_codes": assessment.explanation_codes,
                        "severity": decision.severity.value,
                    },
                    authorized=True,
                )
            )
        return req

    def handle_client_event(self, ps_id: str, client_event: InterventionClientEvent) -> None:
        current_gen = session_lifecycle.current_generation(ps_id)
        session = intervention_registry.get_or_create(ps_id, generation=current_gen)

        if client_event.type == "intervention.toggle_spoken" and client_event.enabled is not None:
            session.spoken_warnings_enabled = client_event.enabled
            return
        if client_event.type == "intervention.set_language" and client_event.locale:
            session.preferred_warning_language = normalize_warning_locale(client_event.locale)
            return

        if client_event.type == "intervention.repeat" and session.active_intervention is not None:
            msg = get_warning_message(
                session.active_intervention.message_id,
                session.preferred_warning_language,
            )
            repeated = session.active_intervention.model_copy(
                update={
                    "intervention_id": str(uuid.uuid4()),
                    "locale": msg.locale,
                    "title": msg.title,
                    "instruction": msg.instruction,
                    "spoken_text": msg.spoken_text,
                    "audio_url": msg.audio_url,
                    "created_at_ms": int(time.time() * 1000),
                }
            )
            session.active_intervention = repeated
            interrupt_events.publish(
                InterruptEvent(
                    event_type="intervention.requested",
                    protection_session_id=ps_id,
                    payload=repeated.model_dump(mode="json"),
                    authorized=True,
                )
            )
            return

        payload = {
            "intervention_id": client_event.intervention_id
            or (session.active_intervention.intervention_id if session.active_intervention else ""),
            "protection_session_id": ps_id,
            "session_generation": current_gen,
            "reason": client_event.reason,
        }
        if client_event.type == "intervention.playing":
            session.playback_status = "playing"
            intervention_registry.transition(
                ps_id, InterventionState.INTERVENTION_PLAYING, expected_generation=current_gen
            )
        elif client_event.type == "intervention.completed":
            session.playback_status = "completed"
        elif client_event.type == "intervention.failed":
            session.playback_status = "failed"
        elif client_event.type == "intervention.acknowledged":
            intervention_registry.transition(
                ps_id, InterventionState.INTERVENTION_ACKNOWLEDGED, expected_generation=current_gen
            )
        elif client_event.type == "intervention.cancelled":
            session.playback_status = "idle"

        interrupt_events.publish(
            InterruptEvent(
                event_type=client_event.type,  # type: ignore[arg-type]
                protection_session_id=ps_id,
                payload=payload,
                authorized=True,
            )
        )


interrupt_engine = RukoInterruptEngine()
