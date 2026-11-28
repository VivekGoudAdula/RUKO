"""RUKO Voice — Bounded session-scoped rolling transcript store & Module 05 dispatcher."""

from __future__ import annotations

import threading
import time
from collections import deque
from collections.abc import Callable

from app.core.config import settings
from app.voice.schemas import TranscriptSegment

TranscriptListener = Callable[[TranscriptSegment], None]


class TranscriptStore:
    """
    Holds rolling transcript segments in memory per protection_session_id.
    Enforces privacy: never persists conversations to disk or application logs.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sessions: dict[str, deque[tuple[float, TranscriptSegment]]] = {}
        self._listeners: list[TranscriptListener] = []

    def subscribe(self, listener: TranscriptListener) -> Callable[[], None]:
        """Register a Module 05 consumer for finalized transcript segments."""
        with self._lock:
            self._listeners.append(listener)

        def unsubscribe() -> None:
            with self._lock:
                if listener in self._listeners:
                    self._listeners.remove(listener)

        return unsubscribe

    def append(self, segment: TranscriptSegment) -> None:
        now = time.monotonic()
        window = float(settings.ruko_transcript_window_seconds)
        with self._lock:
            dq = self._sessions.setdefault(segment.protection_session_id, deque())
            dq.append((now, segment))
            while dq and (now - dq[0][0]) > window:
                dq.popleft()
            listeners = list(self._listeners)

        for listener in listeners:
            try:
                listener(segment)
            except Exception:
                # Never let a downstream consumer break voice pipeline cleanup.
                pass

    def get_window(self, protection_session_id: str) -> list[TranscriptSegment]:
        now = time.monotonic()
        window = float(settings.ruko_transcript_window_seconds)
        with self._lock:
            dq = self._sessions.get(protection_session_id)
            if not dq:
                return []
            while dq and (now - dq[0][0]) > window:
                dq.popleft()
            return [seg for _, seg in dq]

    def clear_session(self, protection_session_id: str) -> None:
        with self._lock:
            self._sessions.pop(protection_session_id, None)


transcript_store = TranscriptStore()
