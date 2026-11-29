"""RUKO Guardian — Authenticated /ws/guardian WebSocket endpoint."""

from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.communication.authorization import authenticate_websocket
from app.core.features import is_phase3_enabled
from app.database.session import get_session_factory
from app.guardian.delivery_service import confirm_delivery_receipt, deliver_pending_on_connect
from app.guardian.events import guardian_events

guardian_ws_router = APIRouter()


@guardian_ws_router.websocket("/ws/guardian")
async def guardian_websocket(websocket: WebSocket) -> None:
    """
    Authenticated WebSocket for connected guardian devices (/ws/guardian).
    Supports multiple tabs, pending reconnect delivery, and delivery receipts.
    """
    if not is_phase3_enabled():
        await websocket.close(code=4403, reason="Guardian alerts are reserved for Round 3")
        return

    db = get_session_factory()()
    try:
        auth = authenticate_websocket(websocket, db)
    finally:
        db.close()

    if auth is None or auth.user.role != "guardian":
        await websocket.close(code=4401, reason="Guardian authentication required")
        return

    guardian_id = auth.user.id
    await websocket.accept()
    unregister = guardian_events.register_guardian_socket(
        guardian_id, asyncio.get_running_loop(), websocket
    )

    try:
        db_sync = get_session_factory()()
        try:
            deliver_pending_on_connect(db_sync, guardian_id=guardian_id)
        finally:
            db_sync.close()

        await websocket.send_json(
            {"type": "guardian.connected", "payload": {"guardian_id": guardian_id}}
        )

        while True:
            raw_text = await websocket.receive_text()
            if len(raw_text.encode("utf-8")) > 4096:
                continue
            try:
                msg = json.loads(raw_text)
            except json.JSONDecodeError:
                continue
            if not isinstance(msg, dict):
                continue

            if msg.get("type") == "guardian.alert.received":
                alert_id = msg.get("alert_id") or (msg.get("payload") or {}).get("alert_id")
                if isinstance(alert_id, str) and alert_id:
                    db_ack = get_session_factory()()
                    try:
                        confirm_delivery_receipt(db_ack, guardian_id=guardian_id, alert_id=alert_id)
                    finally:
                        db_ack.close()
    except WebSocketDisconnect:
        pass
    finally:
        unregister()
