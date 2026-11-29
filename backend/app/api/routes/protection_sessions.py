"""RUKO API — Protection session routes (/api/sessions/*)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.database.models.user import User
from app.database.session import get_db
from app.domains.protection.schemas import (
    ProtectionSessionCreateRequest,
    ProtectionSessionListResponse,
    ProtectionSessionResponse,
)
from app.domains.protection.service import (
    cancel_protection_session,
    create_protection_session,
    end_protection_session,
    get_protection_session,
    join_protection_session,
    leave_protection_session,
    list_protection_sessions,
    mark_session_ready,
)
from app.security.authorization import (
    AuthenticatedContext,
    get_current_user,
    require_csrf,
    require_elder,
)

router = APIRouter(prefix="/sessions", tags=["Protection Sessions"])


@router.post("", response_model=ProtectionSessionResponse, status_code=201)
def create_session(
    payload: ProtectionSessionCreateRequest,
    request: Request,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> ProtectionSessionResponse:
    """Create an isolated protection session (elder only)."""
    elder = require_elder(auth)
    created = create_protection_session(
        db,
        elder=elder,
        payload=payload,
        request_id=getattr(request.state, "request_id", None),
    )
    response.headers["Cache-Control"] = "no-store"
    return created


@router.get("", response_model=ProtectionSessionListResponse)
def list_sessions(
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProtectionSessionListResponse:
    """List protection sessions authorized for the current user."""
    response.headers["Cache-Control"] = "no-store"
    return ProtectionSessionListResponse(sessions=list_protection_sessions(db, user))


@router.get("/{session_id}", response_model=ProtectionSessionResponse)
def get_session(
    session_id: str,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProtectionSessionResponse:
    """Retrieve a single protection session if authorized."""
    response.headers["Cache-Control"] = "no-store"
    return get_protection_session(db, user, session_id)


@router.post("/{session_id}/ready", response_model=ProtectionSessionResponse)
def ready_session(
    session_id: str,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> ProtectionSessionResponse:
    """Mark a protection session ready after verifying current monitoring consent."""
    elder = require_elder(auth)
    updated = mark_session_ready(db, elder=elder, session_id=session_id)
    response.headers["Cache-Control"] = "no-store"
    return updated


@router.post("/{session_id}/join", response_model=ProtectionSessionResponse)
def join_session(
    session_id: str,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> ProtectionSessionResponse:
    """Join an authorized protection session (owner or linked guardian)."""
    updated = join_protection_session(db, user=auth.user, session_id=session_id)
    response.headers["Cache-Control"] = "no-store"
    return updated


@router.post("/{session_id}/leave", response_model=ProtectionSessionResponse)
def leave_session(
    session_id: str,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> ProtectionSessionResponse:
    """Leave a protection session."""
    updated = leave_protection_session(db, user=auth.user, session_id=session_id)
    response.headers["Cache-Control"] = "no-store"
    return updated


@router.post("/{session_id}/end", response_model=ProtectionSessionResponse)
def end_session(
    session_id: str,
    request: Request,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> ProtectionSessionResponse:
    """End a protection session (owner only)."""
    elder = require_elder(auth)
    updated = end_protection_session(
        db,
        elder=elder,
        session_id=session_id,
        request_id=getattr(request.state, "request_id", None),
    )
    from app.interrupt.engine import interrupt_engine
    from app.sense.engine import sense_engine
    from app.takeover.engine import takeover_engine

    sense_engine.clear_session_state(session_id)
    interrupt_engine.clear_session(session_id)
    takeover_engine.clear_for_protection_session(session_id, reason="session_ended")
    response.headers["Cache-Control"] = "no-store"
    return updated


@router.post("/{session_id}/cancel", response_model=ProtectionSessionResponse)
def cancel_session(
    session_id: str,
    request: Request,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> ProtectionSessionResponse:
    """Cancel a protection session (owner only)."""
    elder = require_elder(auth)
    updated = cancel_protection_session(
        db,
        elder=elder,
        session_id=session_id,
        request_id=getattr(request.state, "request_id", None),
    )
    from app.interrupt.engine import interrupt_engine
    from app.sense.engine import sense_engine
    from app.takeover.engine import takeover_engine

    sense_engine.clear_session_state(session_id)
    interrupt_engine.clear_session(session_id)
    takeover_engine.clear_for_protection_session(session_id, reason="session_ended")
    response.headers["Cache-Control"] = "no-store"
    return updated
