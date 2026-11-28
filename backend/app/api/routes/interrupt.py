"""RUKO API — Ruko Interrupt status and session snapshot routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.database.models.user import User
from app.database.session import get_db
from app.interrupt.engine import interrupt_engine
from app.interrupt.message_library import list_warning_audio_coverage
from app.interrupt.schemas import InterventionSessionSnapshot
from app.security.authorization import get_current_user
from app.sense.authorization import can_read_session_risk

router = APIRouter(prefix="/interrupt", tags=["Interrupt"])


@router.get("/status")
def get_interrupt_status(
    response: Response,
    _user: User = Depends(get_current_user),
) -> dict:
    """Return Ruko Interrupt policy readiness and bundled warning audio coverage."""
    response.headers["Cache-Control"] = "no-store"
    return {
        "status": "available",
        "audio_coverage": list_warning_audio_coverage(),
    }


@router.get("/sessions/{session_id}", response_model=InterventionSessionSnapshot)
def get_session_intervention_state(
    session_id: str,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterventionSessionSnapshot:
    """Return authorized session-scoped intervention state."""
    allowed, reason = can_read_session_risk(db, user_id=user.id, protection_session_id=session_id)
    if not allowed:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=reason)
    response.headers["Cache-Control"] = "no-store"
    return interrupt_engine.get_snapshot(session_id)
