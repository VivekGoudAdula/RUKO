"""RUKO Rescue — Consent-gated, bounded session evidence & metadata collector."""

from __future__ import annotations

import threading
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime

from app.database.models.protection_session import ProtectionSession
from app.database.session import get_session_factory
from app.domains.consent.schemas import ConsentScope
from app.domains.consent.service import is_consent_granted
from app.guardian.events import GuardianEvent, guardian_events
from app.interrupt.events import InterruptEvent, interrupt_events
from app.rescue.config import MAX_EVIDENCE_PER_SESSION
from app.rescue.redaction import redact_sensitive_text
from app.sense.authorization import session_lifecycle
from app.sense.events import RiskEvent, sense_events
from app.takeover.events import TakeoverEvent, takeover_events
from app.utils.timestamps import utcnow


@dataclass
class CollectedEvidenceItem:
    source_event_id: str
    evidence_type: str
    redacted_content: str
    signal_category: str
    speaker_attribution: str
    recognition_uncertainty: str
    occurred_at: datetime


@dataclass
class SessionIncidentBuffer:
    protection_session_id: str
    call_id: str | None = None
    source_mode: str = "webrtc"
    peak_risk_score: int = 0
    peak_risk_level: str = "low"
    incident_category: str = "none"
    signal_codes: set[str] = field(default_factory=set)
    protective_actions: list[str] = field(default_factory=list)
    evidence: deque[CollectedEvidenceItem] = field(
        default_factory=lambda: deque(maxlen=MAX_EVIDENCE_PER_SESSION)
    )
    seen_event_ids: set[str] = field(default_factory=set)


class RescueEvidenceCollector:
    """
    Collects bounded, redacted evidence in memory ONLY while incident_evidence_retention
    consent is granted. Clears immediately on consent revocation.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sessions: dict[str, SessionIncidentBuffer] = {}
        self._unsubs: list = []

    def start(self) -> None:
        with self._lock:
            if self._unsubs:
                return
            self._unsubs = [
                sense_events.subscribe(self._on_sense_event),
                interrupt_events.subscribe(self._on_interrupt_event),
                guardian_events.subscribe(self._on_guardian_event),
                takeover_events.subscribe(self._on_takeover_event),
            ]

    def stop(self) -> None:
        with self._lock:
            for unsub in self._unsubs:
                try:
                    unsub()
                except Exception:
                    pass
            self._unsubs.clear()

    def _has_retention_consent(self, ps_id: str) -> bool:
        db = get_session_factory()()
        try:
            ps = db.query(ProtectionSession).filter(ProtectionSession.id == ps_id).one_or_none()
            if ps is None:
                return False
            return is_consent_granted(db, ps.owner_id, ConsentScope.incident_evidence_retention)
        finally:
            db.close()

    def _get_or_create(self, ps_id: str) -> SessionIncidentBuffer:
        buf = self._sessions.get(ps_id)
        if buf is None:
            buf = SessionIncidentBuffer(protection_session_id=ps_id)
            self._sessions[ps_id] = buf
        return buf

    def _append_action(self, buf: SessionIncidentBuffer, action: str) -> None:
        if action not in buf.protective_actions:
            buf.protective_actions.append(action)

    def _on_sense_event(self, event: RiskEvent) -> None:
        a = event.assessment
        ps_id = a.protection_session_id
        gen = session_lifecycle.current_generation(ps_id)

        with self._lock:
            buf = self._get_or_create(ps_id)
            if a.call_id:
                buf.call_id = a.call_id
                buf.source_mode = "webrtc"
            elif a.speaker_attribution == "mixed":
                buf.source_mode = "speakerphone"
            if a.risk_score >= buf.peak_risk_score:
                buf.peak_risk_score = a.risk_score
                buf.peak_risk_level = a.risk_level.value
            if a.suspected_category != "none":
                buf.incident_category = a.suspected_category
            for s in a.signals:
                buf.signal_codes.add(s.value)

        if not self._has_retention_consent(ps_id):
            return
        if session_lifecycle.current_generation(ps_id) != gen:
            return

        with self._lock:
            buf = self._get_or_create(ps_id)
            for ev in a.evidence:
                if ev.negated_or_educational:
                    continue
                ev_key = f"{ev.segment_id}:{ev.signal.value}"
                if ev_key in buf.seen_event_ids:
                    continue
                buf.seen_event_ids.add(ev_key)
                buf.evidence.append(
                    CollectedEvidenceItem(
                        source_event_id=ev.segment_id,
                        evidence_type="system_observation",
                        redacted_content=redact_sensitive_text(ev.matched_text),
                        signal_category=ev.signal.value,
                        speaker_attribution=ev.speaker,
                        recognition_uncertainty=a.analysis_quality,
                        occurred_at=utcnow(),
                    )
                )

    def _on_interrupt_event(self, event: InterruptEvent) -> None:
        ps_id = event.protection_session_id
        with self._lock:
            buf = self._get_or_create(ps_id)
            if event.event_type == "intervention.requested":
                self._append_action(buf, "Spoken safety warning requested")
            elif event.event_type == "intervention.completed":
                self._append_action(buf, "Spoken safety warning playback completed")
            elif event.event_type == "intervention.failed":
                self._append_action(buf, "Spoken safety warning playback failed (visual shown)")

    def _on_guardian_event(self, event: GuardianEvent) -> None:
        ps_id = event.protection_session_id
        with self._lock:
            buf = self._get_or_create(ps_id)
            if event.event_type == "guardian.alert.created":
                self._append_action(buf, "Guardian alert created")
            elif event.event_type == "guardian.alert.received":
                self._append_action(buf, "Guardian device receipt confirmed")
            elif event.event_type == "guardian.alert.acknowledged":
                self._append_action(buf, "Guardian acknowledged alert")
            elif event.event_type == "guardian.safety_check.responded":
                self._append_action(buf, "Elder safety check response recorded")

    def _on_takeover_event(self, event: TakeoverEvent) -> None:
        ps_id = event.protection_session_id
        with self._lock:
            buf = self._get_or_create(ps_id)
            if event.event_type == "takeover.authorized":
                self._append_action(buf, "Elder authorized Ruko voice takeover")
            elif event.event_type == "takeover.started":
                self._append_action(buf, "Ruko replaced outgoing WebRTC audio track")
            elif event.event_type == "takeover.completed":
                self._append_action(buf, "Ruko takeover completed and microphone restored")

    def snapshot_buffer(self, ps_id: str) -> SessionIncidentBuffer | None:
        with self._lock:
            return self._sessions.get(ps_id)

    def clear_session_evidence(self, ps_id: str) -> None:
        with self._lock:
            buf = self._sessions.get(ps_id)
            if buf is not None:
                buf.evidence.clear()
                buf.seen_event_ids.clear()


evidence_collector = RescueEvidenceCollector()
