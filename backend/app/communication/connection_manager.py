"""RUKO Communication — In-memory authenticated WebSocket connection manager.

Note: Single-process in-memory registry for the hackathon prototype.
Multi-worker deployments would require an external pub/sub broker (e.g. Redis).
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

from fastapi import WebSocket


@dataclass(frozen=True)
class ConnectionMeta:
    user_id: str
    session_id: str


class ConnectionManager:
    """Tracks active WebSocket connections per authenticated user_id."""

    def __init__(self) -> None:
        self._user_connections: dict[str, set[WebSocket]] = {}
        self._meta: dict[WebSocket, ConnectionMeta] = {}
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, *, user_id: str, session_id: str) -> None:
        await websocket.accept()
        async with self._lock:
            self._user_connections.setdefault(user_id, set()).add(websocket)
            self._meta[websocket] = ConnectionMeta(user_id=user_id, session_id=session_id)

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            meta = self._meta.pop(websocket, None)
            if meta is not None:
                conns = self._user_connections.get(meta.user_id)
                if conns is not None:
                    conns.discard(websocket)
                    if not conns:
                        self._user_connections.pop(meta.user_id, None)

    async def send_to_user(self, user_id: str, message: dict[str, Any]) -> int:
        """Send a JSON event to all active tabs for `user_id`. Returns delivery count."""
        async with self._lock:
            sockets = list(self._user_connections.get(user_id, ()))

        delivered = 0
        stale: list[WebSocket] = []
        for ws in sockets:
            try:
                await ws.send_json(message)
                delivered += 1
            except Exception:
                stale.append(ws)

        for ws in stale:
            await self.disconnect(ws)
        return delivered

    async def close_session_connections(self, session_id: str) -> None:
        """Close all WebSocket connections bound to a revoked/logged-out auth session."""
        async with self._lock:
            targets = [ws for ws, meta in self._meta.items() if meta.session_id == session_id]
        for ws in targets:
            try:
                await ws.close(code=4401, reason="Session revoked")
            except Exception:
                pass
            await self.disconnect(ws)

    def has_active_connection(self, user_id: str) -> bool:
        return bool(self._user_connections.get(user_id))


connection_manager = ConnectionManager()
