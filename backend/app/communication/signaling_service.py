"""RUKO Communication — Authenticated WebSocket signaling dispatcher."""

from __future__ import annotations

from fastapi import WebSocket
from pydantic import ValidationError as PydanticValidationError
from sqlalchemy.orm import Session

from app.communication.authorization import is_session_still_valid
from app.communication.call_service import (
    accept_call,
    get_call_for_participant,
    toggle_call_protection,
    transition_call_status,
)
from app.communication.call_state import CallStatus
from app.communication.connection_manager import connection_manager
from app.communication.event_schemas import (
    CallAcceptPayload,
    CallIceCandidatePayload,
    CallProtectionTogglePayload,
    CallSdpPayload,
    WsEnvelope,
)
from app.core.exceptions import ErrorCode, RukoError
from app.database.models.user import User


async def _send_error(
    websocket: WebSocket,
    *,
    code: str,
    message: str,
    call_id: str | None = None,
    request_id: str | None = None,
) -> None:
    await websocket.send_json(
        {
            "type": "call.error",
            "call_id": call_id,
            "request_id": request_id,
            "payload": {"code": code, "message": message},
        }
    )


async def handle_ws_event(
    *,
    websocket: WebSocket,
    db: Session,
    user: User,
    session_id: str,
    envelope: WsEnvelope,
) -> bool:
    """
    Dispatch an authenticated signaling message.
    Returns False if the session is no longer valid and connection should close.
    """
    if envelope.type == "connection.ping":
        await websocket.send_json(
            {"type": "connection.pong", "request_id": envelope.request_id, "payload": {}}
        )
        return True

    if not is_session_still_valid(db, session_id, user.id):
        await _send_error(
            websocket,
            code=ErrorCode.AUTHENTICATION_REQUIRED.value,
            message="Session expired or revoked.",
            request_id=envelope.request_id,
        )
        return False

    if not envelope.call_id:
        await _send_error(
            websocket,
            code=ErrorCode.VALIDATION_ERROR.value,
            message="call_id is required for signaling events.",
            request_id=envelope.request_id,
        )
        return True

    call_id = envelope.call_id
    try:
        if envelope.type == "call.accept":
            body = CallAcceptPayload.model_validate(envelope.payload)
            call_resp = accept_call(
                db,
                call_id=call_id,
                user=user,
                protection_requested=body.protection_requested,
                request_id=envelope.request_id,
            )
            event = {
                "type": "call.accepted",
                "call_id": call_id,
                "request_id": envelope.request_id,
                "payload": call_resp.model_dump(mode="json"),
            }
            await connection_manager.send_to_user(call_resp.caller_user_id, event)
            await connection_manager.send_to_user(call_resp.recipient_user_id, event)
            return True

        if envelope.type in ("call.reject", "call.cancel", "call.end", "call.connected"):
            target_map = {
                "call.reject": CallStatus.DECLINED,
                "call.cancel": CallStatus.CANCELLED,
                "call.end": CallStatus.ENDED,
                "call.connected": CallStatus.CONNECTED,
            }
            target = target_map[envelope.type]
            call_resp = transition_call_status(
                db,
                call_id=call_id,
                user=user,
                target=target,
                request_id=envelope.request_id,
            )
            out_type = (
                "call.connected" if target == CallStatus.CONNECTED else "call.ended"
            )
            event = {
                "type": out_type,
                "call_id": call_id,
                "request_id": envelope.request_id,
                "payload": call_resp.model_dump(mode="json"),
            }
            await connection_manager.send_to_user(call_resp.caller_user_id, event)
            await connection_manager.send_to_user(call_resp.recipient_user_id, event)
            return True

        if envelope.type == "call.protection_changed":
            body = CallProtectionTogglePayload.model_validate(envelope.payload)
            call_resp = toggle_call_protection(
                db,
                call_id=call_id,
                user=user,
                protection_requested=body.protection_requested,
                request_id=envelope.request_id,
            )
            event = {
                "type": "call.protection_changed",
                "call_id": call_id,
                "request_id": envelope.request_id,
                "payload": call_resp.model_dump(mode="json"),
            }
            await connection_manager.send_to_user(call_resp.caller_user_id, event)
            await connection_manager.send_to_user(call_resp.recipient_user_id, event)
            return True

        if envelope.type in ("call.offer", "call.answer", "call.ice_candidate"):
            call = get_call_for_participant(db, call_id=call_id, user_id=user.id)
            if envelope.type in ("call.offer", "call.answer"):
                validated = CallSdpPayload.model_validate(envelope.payload).model_dump()
            else:
                validated = CallIceCandidatePayload.model_validate(envelope.payload).model_dump()

            peer_id = (
                call.recipient_user_id
                if user.id == call.caller_user_id
                else call.caller_user_id
            )
            await connection_manager.send_to_user(
                peer_id,
                {
                    "type": envelope.type,
                    "call_id": call_id,
                    "request_id": envelope.request_id,
                    "payload": validated,
                },
            )
            return True

        await _send_error(
            websocket,
            code=ErrorCode.BAD_REQUEST.value,
            message=f"Unsupported signaling event '{envelope.type}'.",
            call_id=call_id,
            request_id=envelope.request_id,
        )
    except (RukoError, PydanticValidationError) as exc:
        code = exc.code.value if isinstance(exc, RukoError) else ErrorCode.VALIDATION_ERROR.value
        msg = exc.message if isinstance(exc, RukoError) else "Invalid signaling payload."
        await _send_error(
            websocket,
            code=code,
            message=msg,
            call_id=call_id,
            request_id=envelope.request_id,
        )
    return True
