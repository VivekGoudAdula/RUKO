"""RUKO Sense — Thread-safe, session-isolated temporal behavioural risk memory."""

from __future__ import annotations

import threading
import time
from collections import deque
from dataclasses import dataclass, field

from app.sense.config import (
    MAX_EVIDENCE_ITEMS,
    MAX_SEGMENTS_PER_SESSION,
    TEMPORAL_MEMORY_RETENTION_SECONDS,
)
from app.sense.schemas import RiskAssessment, RiskLevel, SignalEvidence, SignalStrength
from app.sense.temporal.decay import compute_decay_factor


@dataclass
class SignalHistoryEntry:
    signal: str
    first_seen_mono: float
    last_seen_mono: float
    peak_strength: SignalStrength
    occurrence_count: int = 1
    active_from_caller_or_mixed: bool = False
    negated_only: bool = True


@dataclass
class SessionRiskState:
    protection_session_id: str
    seen_segment_ids: deque[str] = field(
        default_factory=lambda: deque(maxlen=MAX_SEGMENTS_PER_SESSION)
    )
    signal_history: dict[str, SignalHistoryEntry] = field(default_factory=dict)
    evidence_ring: deque[SignalEvidence] = field(
        default_factory=lambda: deque(maxlen=MAX_EVIDENCE_ITEMS)
    )
    previous_risk_level: RiskLevel = RiskLevel.LOW
    current_assessment: RiskAssessment | None = None
    last_emitted_dedup_key: str = ""
    last_emitted_level: RiskLevel = RiskLevel.LOW
    last_emitted_score: int = 0
    low_quality_count: int = 0
    total_segments: int = 0


_STRENGTH_RANK = {
    SignalStrength.WEAK: 1,
    SignalStrength.MODERATE: 2,
    SignalStrength.STRONG: 3,
}


class TemporalMemoryStore:
    """
    Maintains compact derived behavioural signal memory per protection_session_id.
    Never shares state across users and clears immediately on stop/revocation.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sessions: dict[str, SessionRiskState] = {}

    def get_or_create(self, protection_session_id: str) -> SessionRiskState:
        with self._lock:
            state = self._sessions.get(protection_session_id)
            if state is None:
                state = SessionRiskState(protection_session_id=protection_session_id)
                self._sessions[protection_session_id] = state
            return state

    def is_duplicate_segment(self, protection_session_id: str, segment_id: str) -> bool:
        with self._lock:
            state = self._sessions.get(protection_session_id)
            return state is not None and segment_id in state.seen_segment_ids

    def record_segment_signals(
        self,
        *,
        protection_session_id: str,
        segment_id: str,
        speaker: str,
        quality: str,
        evidence_items: list[SignalEvidence],
    ) -> tuple[dict[str, float], list[SignalEvidence]]:
        """
        Update session memory with new segment evidence, prune expired entries,
        and return decayed per-signal weights (0..1) + recent evidence list.
        """
        now = time.monotonic()
        with self._lock:
            state = self._sessions.get(protection_session_id)
            if state is None:
                state = SessionRiskState(protection_session_id=protection_session_id)
                self._sessions[protection_session_id] = state

            if segment_id in state.seen_segment_ids:
                return self._compute_decayed_unlocked(state, now), list(state.evidence_ring)

            state.seen_segment_ids.append(segment_id)
            state.total_segments += 1
            if quality != "usable":
                state.low_quality_count += 1

            # Prune expired signal history.
            expired = [
                sig
                for sig, entry in state.signal_history.items()
                if (now - entry.last_seen_mono) > TEMPORAL_MEMORY_RETENTION_SECONDS
            ]
            for sig in expired:
                del state.signal_history[sig]

            is_non_elder = speaker in ("caller", "mixed")
            for item in evidence_items:
                sig_key = item.signal.value
                state.evidence_ring.append(item)
                existing = state.signal_history.get(sig_key)
                if existing is None:
                    state.signal_history[sig_key] = SignalHistoryEntry(
                        signal=sig_key,
                        first_seen_mono=now,
                        last_seen_mono=now,
                        peak_strength=item.strength,
                        occurrence_count=1,
                        active_from_caller_or_mixed=(
                            is_non_elder and not item.negated_or_educational
                        ),
                        negated_only=item.negated_or_educational,
                    )
                else:
                    existing.last_seen_mono = now
                    existing.occurrence_count += 1
                    if _STRENGTH_RANK[item.strength] > _STRENGTH_RANK[existing.peak_strength]:
                        existing.peak_strength = item.strength
                    if not item.negated_or_educational:
                        existing.negated_only = False
                        if is_non_elder:
                            existing.active_from_caller_or_mixed = True

            return self._compute_decayed_unlocked(state, now), list(state.evidence_ring)

    def _compute_decayed_unlocked(self, state: SessionRiskState, now: float) -> dict[str, float]:
        decayed: dict[str, float] = {}
        for sig_key, entry in state.signal_history.items():
            if entry.negated_only:
                continue
            age = now - entry.last_seen_mono
            decay = compute_decay_factor(age)
            # Elder-only repetition of a phrase gets 0.35x weight unless caller also said it.
            speaker_factor = 1.0 if entry.active_from_caller_or_mixed else 0.35
            strength_factor = (
                1.0
                if entry.peak_strength == SignalStrength.STRONG
                else (0.75 if entry.peak_strength == SignalStrength.MODERATE else 0.4)
            )
            # Saturation: repeated occurrences of the same phrase do NOT scale unboundedly.
            decayed[sig_key] = round(min(1.0, decay * speaker_factor * strength_factor), 3)
        return decayed

    def update_assessment(self, protection_session_id: str, assessment: RiskAssessment) -> None:
        with self._lock:
            state = self._sessions.get(protection_session_id)
            if state is None:
                return
            if state.current_assessment is not None:
                state.previous_risk_level = state.current_assessment.risk_level
            state.current_assessment = assessment

    def should_emit_event(
        self, protection_session_id: str, assessment: RiskAssessment
    ) -> tuple[bool, bool]:
        """
        Deduplicate redundant risk updates.
        Returns (should_emit, is_escalation).
        """
        with self._lock:
            state = self._sessions.get(protection_session_id)
            if state is None:
                return False, False
            level_changed = assessment.risk_level != state.last_emitted_level
            escalated = (
                assessment.risk_level == RiskLevel.HIGH
                and state.last_emitted_level != RiskLevel.HIGH
            ) or (
                assessment.risk_level == RiskLevel.ELEVATED
                and state.last_emitted_level == RiskLevel.LOW
            )
            new_evidence = assessment.dedup_key != state.last_emitted_dedup_key
            score_jump = abs(assessment.risk_score - state.last_emitted_score) >= 12
            if level_changed or new_evidence or score_jump or state.total_segments == 1:
                state.last_emitted_level = assessment.risk_level
                state.last_emitted_dedup_key = assessment.dedup_key
                state.last_emitted_score = assessment.risk_score
                return True, escalated
            return False, False

    def get_latest(self, protection_session_id: str) -> RiskAssessment | None:
        with self._lock:
            state = self._sessions.get(protection_session_id)
            return state.current_assessment if state else None

    def clear_session(self, protection_session_id: str) -> None:
        with self._lock:
            self._sessions.pop(protection_session_id, None)

    def active_session_count(self) -> int:
        with self._lock:
            return len(self._sessions)


temporal_memory = TemporalMemoryStore()
