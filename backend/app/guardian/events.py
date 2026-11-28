"""RUKO Guardian — Real-time event bus, /ws/guardian connections, and Module 08/09 hooks."""

from __future__ import annotations

import asyncio
import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from fastapi import WebSocket

GuardianEventSubscriber = Callable[["GuardianEvent"], None]


@dataclass(frozen=True)
class GuardianEvent:
    """Canonical Module 07 event for WebSocket clients and Module 08/09 consumers."""

    event_type: str
    protection_session_id: str
    elder_id: str
    payload: dict[str, Any]
    guardian_id: str | None = None


class GuardianEventBus:
    """
    Manages authenticated multi-tab /ws/guardian WebSockets, elder-session WS hooks,
    and internal Module 08/09 subscribers. Never broadcasts globally.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: list[GuardianEventSubscriber] = []
        self._guardian_sockets: dict[str, list[tuple[asyncio.AbstractEventLoop, WebSocket]]] = {}
        self._elder_session_hooks: dict[
            str, tuple[asyncio.AbstractEventLoop, Callable[[str, dict[str, Any]], None]]
        ] = {}

    def subscribe(self, listener: GuardianEventSubscriber) -> Callable[[], None]:
        """Register an internal Module 08/09 consumer."""
        with self._lock:
            self._subscribers.append(listener)

        def unsubscribe() -> None:
            with self._lock:
                if listener in self._subscribers:
                    self._subscribers.remove(listener)

        return unsubscribe

    def register_guardian_socket(
        self, guardian_id: str, loop: asyncio.AbstractEventLoop, ws: WebSocket
    ) -> Callable[[], None]:
        with self._lock:
            self._guardian_sockets.setdefault(guardian_id, []).append((loop, ws))

        def unregister() -> None:
            with self._lock:
                conns = self._guardian_sockets.get(guardian_id, [])
                self._guardian_sockets[guardian_id] = [c for c in conns if c[1] is not ws]
                if not self._guardian_sockets[guardian_id]:
                    self._guardian_sockets.pop(guardian_id, None)

        return unregister

    def register_elder_session_hook(
        self,
        protection_session_id: str,
        loop: asyncio.AbstractEventLoop,
        callback: Callable[[str, dict[str, Any]], None],
    ) -> Callable[[], None]:
        with self._lock:
            self._elder_session_hooks[protection_session_id] = (loop, callback)

        def unregister() -> None:
            with self._lock:
                self._elder_session_hooks.pop(protection_session_id, None)

        return unregister

    def is_guardian_connected(self, guardian_id: str) -> bool:
        with self._lock:
            return bool(self._guardian_sockets.get(guardian_id))

    def send_to_guardian(self, guardian_id: str, event_type: str, payload: dict[str, Any]) -> bool:
        with self._lock:
            conns = list(self._guardian_sockets.get(guardian_id, []))
        if not conns:
            return False

        sent_any = False
        msg = {"type": event_type, "payload": payload}
        for loop, ws in conns:
            try:
                asyncio.run_coroutine_threadsafe(ws.send_json(msg), loop)
                sent_any = True
            except RuntimeError:
                pass
        return sent_any

    def send_to_elder_session(
        self, protection_session_id: str, event_type: str, payload: dict[str, Any]
    ) -> bool:
        with self._lock:
            entry = self._elder_session_hooks.get(protection_session_id)
        if entry is None:
            return False
        loop, cb = entry
        try:
            loop.call_soon_threadsafe(cb, event_type, payload)
            return True
        except RuntimeError:
            return False

    def publish(self, event: GuardianEvent) -> None:
        with self._lock:
            subs = list(self._subscribers)
        for sub in subs:
            try:
                sub(event)
            except Exception:
                pass


guardian_events = GuardianEventBus()
