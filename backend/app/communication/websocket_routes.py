"""RUKO Communication — Authenticated WebSocket endpoint (/ws/communication)."""

from __future__ import annotations

import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from app.communication.authorization import authenticate_websocket
from app.communication.connection_manager import connection_manager
from app.communication.event_schemas import WsEnvelope
from app.communication.signaling_service import handle_ws_event
from app.core.config import settings
from app.database.session import get_session_factory

ws_router = APIRouter()


@ws_router.websocket("/ws/communication")
async def communication_websocket(websocket: WebSocket) -> None:
    """
    Authenticated WebSocket endpoint for call notifications and WebRTC signaling.

    Rejects unauthenticated or cross-origin connections before accepting.
    """
    db = get_session_factory()()
    try:
        auth = authenticate_websocket(websocket, db)
    finally:
        db.close()

    if auth is None:
        await websocket.close(code=4401, reason="Authentication required")
        return

    user_id = auth.user.id
    session_id = auth.session.id
    await connection_manager.connect(websocket, user_id=user_id, session_id=session_id)

    try:
        while True:
            raw_text = await websocket.receive_text()
            if len(raw_text.encode("utf-8")) > settings.ruko_ws_max_message_bytes:
                await websocket.send_json(
                    {
                        "type": "call.error",
                        "payload": {"code": "VALIDATION_ERROR", "message": "Message too large."},
                    }
                )
                continue

            try:
                data = json.loads(raw_text)
                envelope = WsEnvelope.model_validate(data)
            except (json.JSONDecodeError, ValidationError):
                await websocket.send_json(
                    {
                        "type": "call.error",
                        "payload": {"code": "VALIDATION_ERROR", "message": "Invalid event format."},
                    }
                )
                continue

            step_db = get_session_factory()()
            try:
                # Refresh user inside this unit-of-work session.
                from app.database.models.user import User

                current_user = step_db.query(User).filter(User.id == user_id).one_or_none()
                if current_user is None:
                    break
                keep_open = await handle_ws_event(
                    websocket=websocket,
                    db=step_db,
                    user=current_user,
                    session_id=session_id,
                    envelope=envelope,
                )
                if not keep_open:
                    break
            finally:
                step_db.close()
    except WebSocketDisconnect:
        pass
    finally:
        await connection_manager.disconnect(websocket)
