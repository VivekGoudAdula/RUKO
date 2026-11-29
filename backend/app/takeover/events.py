"""RUKO Takeover — Internal Module 09 lifecycle bus and WebSocket delivery."""

from __future__ import annotations

import asyncio
import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

TakeoverSubscriber = Callable[["TakeoverEvent"], None]


@dataclass(frozen=True)
class TakeoverEvent:
    event_type: str
    call_id: str
    protection_session_id: str
    payload: dict[str, Any]
    authorized: bool = True


class TakeoverEventBus:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: list[TakeoverSubscriber] = []
        self._ws_listeners: dict[
            str, tuple[asyncio.AbstractEventLoop, Callable[[str, dict[str, Any]], None]]
        ] = {}

    def subscribe(self, listener: TakeoverSubscriber) -> Callable[[], None]:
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
        callback: Callable[[str, dict[str, Any]], None],
    ) -> Callable[[], None]:
        with self._lock:
            self._ws_listeners[protection_session_id] = (loop, callback)

        def unregister() -> None:
            with self._lock:
                self._ws_listeners.pop(protection_session_id, None)

        return unregister

    def publish(self, event: TakeoverEvent) -> None:
        with self._lock:
            subs = list(self._subscribers)
            ws_entry = self._ws_listeners.get(event.protection_session_id)

        if ws_entry is not None:
            loop, cb = ws_entry
            try:
                loop.call_soon_threadsafe(cb, event.event_type, event.payload)
            except RuntimeError:
                pass

        for sub in subs:
            try:
                sub(event)
            except Exception:
                pass


takeover_events = TakeoverEventBus()
