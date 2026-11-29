"""RUKO API — Takeover status, authorization, and cancellation routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.features import phase3_dependency
from app.database.models.user import User
from app.database.session import get_db
from app.security.authorization import AuthenticatedContext, get_current_user, require_csrf
from app.takeover.authorization import validate_takeover_authorization
from app.takeover.engine import takeover_engine
from app.takeover.response_library import list_takeover_audio_coverage
from app.takeover.schemas import TakeoverAuthorizeRequest, TakeoverSessionSnapshot

router = APIRouter(
    prefix="/takeover",
    tags=["Takeover"],
    dependencies=[Depends(phase3_dependency("ai_caller_takeover"))],
)


@router.get("/status")
def get_takeover_status(
    response: Response,
    _user: User = Depends(get_current_user),
) -> dict:
    """Return Ruko Takeover readiness (WebRTC-only) and bundled response audio coverage."""
    response.headers["Cache-Control"] = "no-store"
    return {
        "status": "available",
        "mode": "controlled_webrtc_only",
        "audio_coverage": list_takeover_audio_coverage(),
    }


@router.get("/calls/{call_id}", response_model=TakeoverSessionSnapshot)
def get_call_takeover_state(
    call_id: str,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TakeoverSessionSnapshot:
    ok, call, ps, err = validate_takeover_authorization(
        db, user_id=user.id, user_role=user.role, call_id=call_id
    )
    if call is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Call not found.")
    if user.id not in (call.caller_user_id, call.recipient_user_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not a call participant.")
    response.headers["Cache-Control"] = "no-store"
    return takeover_engine.get_snapshot(
        call_id=call_id,
        protection_session_id=ps.id if ps else (call.protection_session_id or ""),
        eligible=ok,
        ineligible_reason=err,
    )


@router.post("/calls/{call_id}/authorize", response_model=TakeoverSessionSnapshot)
def post_authorize_takeover(
    call_id: str,
    payload: TakeoverAuthorizeRequest,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
) -> TakeoverSessionSnapshot:
    snap, err = takeover_engine.authorize_takeover(
        user_id=auth.user.id,
        user_role=auth.user.role,
        call_id=call_id,
        scope=payload.scope,
        locale=payload.locale,
    )
    if snap is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")
    response.headers["Cache-Control"] = "no-store"
    return snap


@router.post("/calls/{call_id}/cancel", response_model=TakeoverSessionSnapshot | None)
def post_cancel_takeover(
    call_id: str,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> TakeoverSessionSnapshot | None:
    ok, call, _, err = validate_takeover_authorization(
        db, user_id=auth.user.id, user_role=auth.user.role, call_id=call_id
    )
    if call is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Call not found.")
    if not ok and auth.user.id != call.recipient_user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err or "Not authorized.")
    response.headers["Cache-Control"] = "no-store"
    return takeover_engine.cancel_takeover(call_id=call_id, reason="user_cancelled")
