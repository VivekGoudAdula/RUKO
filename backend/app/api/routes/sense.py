"""RUKO API — Ruko Sense status, session risk, and restricted dev/eval analysis routes."""

from __future__ import annotations

import threading
import time
from collections import deque

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.models.user import User
from app.database.session import get_db
from app.security.authorization import AuthenticatedContext, get_current_user, require_csrf
from app.sense.authorization import can_read_session_risk
from app.sense.engine import sense_engine
from app.sense.schemas import AnalyzeTranscriptRequest, RiskAssessment, SenseStatusResponse
from app.sense.temporal.memory import temporal_memory

router = APIRouter(prefix="/sense", tags=["Sense"])

_RATE_LOCK = threading.Lock()
_ANALYZE_TIMESTAMPS: dict[str, deque[float]] = {}
_MAX_ANALYZE_PER_MIN = 30


@router.get("/status", response_model=SenseStatusResponse)
def get_sense_status(
    response: Response,
    _user: User = Depends(get_current_user),
) -> SenseStatusResponse:
    """Return Ruko Sense engine readiness and optional semantic/classifier availability."""
    response.headers["Cache-Control"] = "no-store"
    return sense_engine.status()


@router.get("/sessions/{session_id}/risk", response_model=RiskAssessment | None)
def get_session_risk(
    session_id: str,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RiskAssessment | None:
    """Return latest session-scoped RiskAssessment if caller is authorized."""
    allowed, reason = can_read_session_risk(db, user_id=user.id, protection_session_id=session_id)
    if not allowed:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=reason)
    response.headers["Cache-Control"] = "no-store"
    return temporal_memory.get_latest(session_id)


@router.post("/analyze", response_model=RiskAssessment)
def analyze_transcript_eval(
    payload: AnalyzeTranscriptRequest,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
) -> RiskAssessment:
    """
    Authenticated, rate-limited development/evaluation endpoint.
    Disabled in public production mode; live monitoring uses /ws/audio/{session_id}.
    """
    if settings.ruko_mode.value == "production":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Stateless transcript analysis is disabled in production mode.",
        )

    now = time.monotonic()
    with _RATE_LOCK:
        dq = _ANALYZE_TIMESTAMPS.setdefault(auth.user.id, deque())
        while dq and (now - dq[0]) > 60.0:
            dq.popleft()
        if len(dq) >= _MAX_ANALYZE_PER_MIN:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded for transcript analysis.",
            )
        dq.append(now)

    response.headers["Cache-Control"] = "no-store"
    return sense_engine.analyze_stateless(
        text=payload.text,
        language=payload.language,
        speaker=payload.speaker,
    )
