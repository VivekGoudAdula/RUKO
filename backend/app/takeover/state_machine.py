"""RUKO Takeover — Call-scoped takeover state machine and generation isolation."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field

from app.takeover.schemas import TakeoverScope, TakeoverState

ALLOWED_TRANSITIONS: dict[TakeoverState, set[TakeoverState]] = {
    TakeoverState.UNAVAILABLE: {TakeoverState.AVAILABLE},
    TakeoverState.AVAILABLE: {
        TakeoverState.AUTHORIZATION_PENDING,
        TakeoverState.AUTHORIZED,
        TakeoverState.UNAVAILABLE,
    },
    TakeoverState.AUTHORIZATION_PENDING: {
        TakeoverState.AUTHORIZED,
        TakeoverState.CANCELLED,
        TakeoverState.AVAILABLE,
    },
    TakeoverState.AUTHORIZED: {
        TakeoverState.PREPARING,
        TakeoverState.ACTIVE,
        TakeoverState.CANCELLED,
        TakeoverState.FAILED,
    },
    TakeoverState.PREPARING: {
        TakeoverState.ACTIVE,
        TakeoverState.CANCELLED,
        TakeoverState.FAILED,
    },
    TakeoverState.ACTIVE: {
        TakeoverState.SPEAKING,
        TakeoverState.DISENGAGING,
        TakeoverState.RESTORING,
        TakeoverState.CANCELLED,
        TakeoverState.FAILED,
    },
    TakeoverState.SPEAKING: {
        TakeoverState.ACTIVE,
        TakeoverState.DISENGAGING,
        TakeoverState.RESTORING,
        TakeoverState.CANCELLED,
        TakeoverState.FAILED,
    },
    TakeoverState.DISENGAGING: {
        TakeoverState.SPEAKING,
        TakeoverState.RESTORING,
        TakeoverState.COMPLETED,
        TakeoverState.CANCELLED,
        TakeoverState.FAILED,
    },
    TakeoverState.RESTORING: {
        TakeoverState.COMPLETED,
        TakeoverState.CANCELLED,
        TakeoverState.FAILED,
    },
    TakeoverState.COMPLETED: {TakeoverState.AVAILABLE},
    TakeoverState.CANCELLED: {TakeoverState.AVAILABLE},
    TakeoverState.FAILED: {TakeoverState.AVAILABLE},
}


@dataclass
class TakeoverSessionData:
    takeover_id: str
    call_id: str
    protection_session_id: str
    elder_id: str
    session_generation: int
    scope: TakeoverScope
    locale: str = "en-IN"
    state: TakeoverState = TakeoverState.AUTHORIZED
    authorized_at_mono: float = field(default_factory=time.monotonic)
    expires_at_mono: float = 0.0
    contextual_responses_used: int = 0
    consumed_segment_ids: set[str] = field(default_factory=set)
    spoken_dedup_keys: set[str] = field(default_factory=set)
    active_response_id: str | None = None
    active_intent: str | None = None
    timer: threading.Timer | None = None


class TakeoverStateRegistry:
    """Thread-safe registry keyed by call_id and indexed by protection_session_id."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._by_call: dict[str, TakeoverSessionData] = {}
        self._call_by_ps: dict[str, str] = {}

    def set_session(self, data: TakeoverSessionData) -> None:
        with self._lock:
            prev = self._by_call.get(data.call_id)
            if prev and prev.timer is not None:
                prev.timer.cancel()
            self._by_call[data.call_id] = data
            self._call_by_ps[data.protection_session_id] = data.call_id

    def get_by_call(self, call_id: str) -> TakeoverSessionData | None:
        with self._lock:
            return self._by_call.get(call_id)

    def get_by_protection_session(self, ps_id: str) -> TakeoverSessionData | None:
        with self._lock:
            call_id = self._call_by_ps.get(ps_id)
            return self._by_call.get(call_id) if call_id else None

    def transition(
        self,
        call_id: str,
        target: TakeoverState,
        *,
        expected_generation: int | None = None,
    ) -> bool:
        with self._lock:
            data = self._by_call.get(call_id)
            if data is None:
                return False
            if expected_generation is not None and data.session_generation != expected_generation:
                return False
            if data.state == target:
                return True
            if target not in ALLOWED_TRANSITIONS.get(data.state, set()):
                return False
            data.state = target
            return True

    def cancel_timer(self, call_id: str) -> None:
        with self._lock:
            data = self._by_call.get(call_id)
            if data and data.timer is not None:
                data.timer.cancel()
                data.timer = None


takeover_registry = TakeoverStateRegistry()
