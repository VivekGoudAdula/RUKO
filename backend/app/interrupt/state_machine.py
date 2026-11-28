"""RUKO Interrupt — Deterministic session-scoped intervention state machine."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field

from app.interrupt.schemas import InterventionRequest, InterventionState

ALLOWED_TRANSITIONS: dict[InterventionState, set[InterventionState]] = {
    InterventionState.INACTIVE: {
        InterventionState.MONITORING,
        InterventionState.MONITORING_UNAVAILABLE,
        InterventionState.STOPPED,
    },
    InterventionState.MONITORING: {
        InterventionState.CAUTION,
        InterventionState.HIGH_RISK,
        InterventionState.INTERVENTION_PENDING,
        InterventionState.MONITORING_UNAVAILABLE,
        InterventionState.STOPPED,
    },
    InterventionState.CAUTION: {
        InterventionState.MONITORING,
        InterventionState.HIGH_RISK,
        InterventionState.INTERVENTION_PENDING,
        InterventionState.MONITORING_UNAVAILABLE,
        InterventionState.STOPPED,
    },
    InterventionState.HIGH_RISK: {
        InterventionState.INTERVENTION_PENDING,
        InterventionState.INTERVENTION_ACKNOWLEDGED,
        InterventionState.SUPPORT_RECOMMENDED,
        InterventionState.MONITORING_UNAVAILABLE,
        InterventionState.STOPPED,
    },
    InterventionState.INTERVENTION_PENDING: {
        InterventionState.INTERVENTION_PLAYING,
        InterventionState.INTERVENTION_ACKNOWLEDGED,
        InterventionState.CAUTION,
        InterventionState.HIGH_RISK,
        InterventionState.SUPPORT_RECOMMENDED,
        InterventionState.MONITORING_UNAVAILABLE,
        InterventionState.STOPPED,
    },
    InterventionState.INTERVENTION_PLAYING: {
        InterventionState.INTERVENTION_ACKNOWLEDGED,
        InterventionState.CAUTION,
        InterventionState.HIGH_RISK,
        InterventionState.SUPPORT_RECOMMENDED,
        InterventionState.INTERVENTION_PENDING,
        InterventionState.STOPPED,
    },
    InterventionState.INTERVENTION_ACKNOWLEDGED: {
        InterventionState.HIGH_RISK,
        InterventionState.CAUTION,
        InterventionState.INTERVENTION_PENDING,
        InterventionState.SUPPORT_RECOMMENDED,
        InterventionState.MONITORING,
        InterventionState.STOPPED,
    },
    InterventionState.SUPPORT_RECOMMENDED: {
        InterventionState.INTERVENTION_PENDING,
        InterventionState.INTERVENTION_PLAYING,
        InterventionState.INTERVENTION_ACKNOWLEDGED,
        InterventionState.STOPPED,
    },
    InterventionState.MONITORING_UNAVAILABLE: {
        InterventionState.MONITORING,
        InterventionState.STOPPED,
    },
    InterventionState.STOPPED: {
        InterventionState.MONITORING,
    },
}


@dataclass
class InterventionSessionData:
    protection_session_id: str
    state: InterventionState = InterventionState.MONITORING
    session_generation: int = 0
    spoken_warnings_enabled: bool = True
    preferred_warning_language: str = "en-IN"
    active_intervention: InterventionRequest | None = None
    last_high_risk_at_mono: float = 0.0
    consecutive_low_count: int = 0
    support_recommended: bool = False
    playback_status: str = "idle"
    auto_warning_count: int = 0
    last_warning_by_severity: dict[str, float] = field(default_factory=dict)
    seen_dedup_keys: dict[str, float] = field(default_factory=dict)


class InterventionStateRegistry:
    """Thread-safe, session-isolated state machine registry for Ruko Interrupt."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sessions: dict[str, InterventionSessionData] = {}

    def get_or_create(
        self,
        protection_session_id: str,
        *,
        generation: int = 0,
        locale: str = "en-IN",
    ) -> InterventionSessionData:
        with self._lock:
            data = self._sessions.get(protection_session_id)
            if data is None or data.session_generation != generation:
                data = InterventionSessionData(
                    protection_session_id=protection_session_id,
                    state=InterventionState.MONITORING,
                    session_generation=generation,
                    preferred_warning_language=locale,
                )
                self._sessions[protection_session_id] = data
            return data

    def transition(
        self,
        protection_session_id: str,
        target: InterventionState,
        *,
        expected_generation: int | None = None,
    ) -> bool:
        with self._lock:
            data = self._sessions.get(protection_session_id)
            if data is None:
                return False
            if expected_generation is not None and data.session_generation != expected_generation:
                return False
            if data.state == target:
                return True
            allowed = ALLOWED_TRANSITIONS.get(data.state, set())
            if target not in allowed:
                return False
            data.state = target
            return True

    def stop_and_clear(self, protection_session_id: str, *, new_generation: int) -> None:
        """Immediately stop interventions, cancel active playback state, and bump generation."""
        with self._lock:
            self._sessions[protection_session_id] = InterventionSessionData(
                protection_session_id=protection_session_id,
                state=InterventionState.STOPPED,
                session_generation=new_generation,
            )

    def get_snapshot(self, protection_session_id: str) -> InterventionSessionData | None:
        with self._lock:
            return self._sessions.get(protection_session_id)

    def record_high_risk_seen(self, protection_session_id: str) -> None:
        with self._lock:
            data = self._sessions.get(protection_session_id)
            if data is not None:
                data.last_high_risk_at_mono = time.monotonic()
                data.consecutive_low_count = 0


intervention_registry = InterventionStateRegistry()
