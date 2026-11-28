"""RUKO Sense — Real-time risk event dispatcher for WebSocket and Modules 06/07."""

from __future__ import annotations

import asyncio
import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from app.sense.schemas import RiskAssessment


@dataclass(frozen=True)
class RiskEvent:
    """Canonical risk event published to WebSocket clients and Module 06/07 consumers."""

    event_type: Literal["risk.updated", "risk.escalated"]
    assessment: RiskAssessment
    authorized: bool = True


RiskSubscriber = Callable[[RiskEvent], None]
WsRiskCallback = Callable[[RiskEvent], None]


class SenseEventBus:
    """Thread-safe event dispatcher with per-session WebSocket callbacks and global Module 06/07 hooks."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: list[RiskSubscriber] = []
        self._ws_listeners: dict[str, tuple[asyncio.AbstractEventLoop, WsRiskCallback]] = {}

    def subscribe(self, listener: RiskSubscriber) -> Callable[[], None]:
        """Register an internal Module 06/07 consumer for risk events."""
        with self._lock:
            self._subscribers.append(listener)

        def unsubscribe() -> None:
            with self._lock:
                if listener in self._subscribers:
                    self._subscribers.remove(listener)

        return unsubscribe

    def register_ws_listener(
        self,
        protection_session_id: str,
        loop: asyncio.AbstractEventLoop,
        callback: WsRiskCallback,
    ) -> Callable[[], None]:
        with self._lock:
            self._ws_listeners[protection_session_id] = (loop, callback)

        def unregister() -> None:
            with self._lock:
                self._ws_listeners.pop(protection_session_id, None)

        return unregister

    def publish(self, event: RiskEvent) -> None:
        with self._lock:
            subs = list(self._subscribers)
            ws_entry = self._ws_listeners.get(event.assessment.protection_session_id)

        if ws_entry is not None:
            loop, cb = ws_entry
            try:
                loop.call_soon_threadsafe(cb, event)
            except RuntimeError:
                pass

        for sub in subs:
            try:
                sub(event)
            except Exception:
                pass


sense_events = SenseEventBus()
