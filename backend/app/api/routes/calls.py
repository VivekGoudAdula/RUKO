"""RUKO API — Controlled call creation, ICE configuration, and call lookup."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.communication.call_service import (
    create_call,
    get_call_response_for_participant,
    list_calls_for_user,
    schedule_ring_timeout,
)
from app.communication.connection_manager import connection_manager
from app.communication.event_schemas import (
    CallCreateRequest,
    CallListResponse,
    CallResponse,
    IceConfigResponse,
    IceServerConfig,
)
from app.core.config import settings
from app.database.session import get_db
from app.security.authorization import AuthenticatedContext, get_current_auth, require_csrf
from app.security.rate_limiting import rate_limiter

router = APIRouter(prefix="/calls", tags=["Calls"])


@router.get("/ice-config", response_model=IceConfigResponse)
def get_ice_config(
    _auth: AuthenticatedContext = Depends(get_current_auth),
) -> IceConfigResponse:
    """Return STUN/TURN ICE server configuration strictly to authenticated users."""
    servers: list[IceServerConfig] = []
    if settings.ruko_stun_urls:
        servers.append(IceServerConfig(urls=settings.ruko_stun_urls))
    if settings.ruko_turn_url:
        servers.append(
            IceServerConfig(
                urls=[settings.ruko_turn_url],
                username=settings.ruko_turn_username,
                credential=settings.ruko_turn_credential,
            )
        )
    return IceConfigResponse(
        ice_servers=servers,
        stun_only_notice=(
            "STUN supports peer-to-peer discovery on standard networks; "
            "restrictive NATs or firewalls may require TURN."
        ),
    )


@router.post("", response_model=CallResponse, status_code=201)
async def initiate_call(
    payload: CallCreateRequest,
    request: Request,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> CallResponse:
    """Initiate a controlled WebRTC call and notify the recipient via WebSocket."""
    rate_limiter.check_and_record(
        f"call_create:{auth.user.id}",
        limit=15,
        window_seconds=60,
        message="Too many call attempts. Please wait a moment.",
    )
    request_id = getattr(request.state, "request_id", None)
    call_resp = create_call(
        db,
        caller=auth.user,
        payload=payload,
        request_id=request_id,
    )
    schedule_ring_timeout(call_resp.id)

    await connection_manager.send_to_user(
        call_resp.recipient_user_id,
        {
            "type": "call.incoming",
            "call_id": call_resp.id,
            "request_id": request_id,
            "payload": call_resp.model_dump(mode="json"),
        },
    )
    return call_resp


@router.get("", response_model=CallListResponse)
def list_calls(
    auth: AuthenticatedContext = Depends(get_current_auth),
    db: Session = Depends(get_db),
) -> CallListResponse:
    """List calls where the authenticated user is caller or recipient."""
    return CallListResponse(calls=list_calls_for_user(db, user_id=auth.user.id))


@router.get("/{call_id}", response_model=CallResponse)
def get_call(
    call_id: str,
    auth: AuthenticatedContext = Depends(get_current_auth),
    db: Session = Depends(get_db),
) -> CallResponse:
    """Get a single call record (caller or recipient only)."""
    return get_call_response_for_participant(
        db, call_id=call_id, user_id=auth.user.id
    )
