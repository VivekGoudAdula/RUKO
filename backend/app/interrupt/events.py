"""RUKO Interrupt — Intervention event bus for WebSocket and Modules 07/08."""

from __future__ import annotations

import asyncio
import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

InterruptEventType = Literal[
    "intervention.requested",
    "intervention.playing",
    "intervention.completed",
    "intervention.acknowledged",
    "intervention.cancelled",
    "intervention.failed",
    "intervention.support_recommended",
]


@dataclass(frozen=True)
class InterruptEvent:
    """Canonical intervention event delivered to WebSocket and Module 07/08 subscribers."""

    event_type: InterruptEventType
    protection_session_id: str
    payload: dict[str, Any]
    authorized: bool = True


InterruptSubscriber = Callable[[InterruptEvent], None]
WsInterruptCallback = Callable[[InterruptEvent], None]


class InterruptEventBus:
    """Thread-safe event bus with per-session WebSocket delivery and Module 07/08 hooks."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: list[InterruptSubscriber] = []
        self._ws_listeners: dict[str, tuple[asyncio.AbstractEventLoop, WsInterruptCallback]] = {}

    def subscribe(self, listener: InterruptSubscriber) -> Callable[[], None]:
        """Register an internal Module 07/08 consumer."""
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
        callback: WsInterruptCallback,
    ) -> Callable[[], None]:
        with self._lock:
            self._ws_listeners[protection_session_id] = (loop, callback)

        def unregister() -> None:
            with self._lock:
                self._ws_listeners.pop(protection_session_id, None)

        return unregister

    def publish(self, event: InterruptEvent) -> None:
        with self._lock:
            subs = list(self._subscribers)
            ws_entry = self._ws_listeners.get(event.protection_session_id)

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


interrupt_events = InterruptEventBus()
