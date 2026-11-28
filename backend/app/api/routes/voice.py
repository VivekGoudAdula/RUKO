"""RUKO API — Speech model readiness and retry endpoints (Module 04)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.security.authorization import AuthenticatedContext, get_current_auth, require_csrf
from app.voice.model_manager import model_manager
from app.voice.schemas import ModelReadinessResponse

router = APIRouter(prefix="/voice", tags=["Voice"])


@router.get("/status", response_model=ModelReadinessResponse)
def get_voice_status(
    _auth: AuthenticatedContext = Depends(get_current_auth),
) -> ModelReadinessResponse:
    """Return local Faster-Whisper and Silero VAD readiness."""
    return model_manager.readiness()


@router.post("/retry", response_model=ModelReadinessResponse)
def retry_voice_model(
    _auth: AuthenticatedContext = Depends(require_csrf),
) -> ModelReadinessResponse:
    """Retry loading the local Faster-Whisper model if previously unavailable."""
    return model_manager.retry()
