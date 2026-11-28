"""RUKO Voice — Event schemas, audio contracts, and Module 05 segment contract."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class AudioSourceType(str, Enum):
    WEBRTC_REMOTE = "webrtc_remote"
    WEBRTC_LOCAL = "webrtc_local"
    AMBIENT_MICROPHONE = "ambient_microphone"


class SpeechLanguage(str, Enum):
    AUTO = "auto"
    EN = "en"
    HI = "hi"
    TE = "te"
    TA = "ta"
    BN = "bn"


class AudioStartMessage(BaseModel):
    type: str = Field(pattern="^audio\\.start$")
    source: AudioSourceType
    call_id: str | None = Field(default=None, max_length=64)
    sample_rate: int = Field(ge=16000, le=16000)
    channels: int = Field(ge=1, le=1)
    encoding: str = Field(pattern="^pcm_s16le$")
    language: SpeechLanguage = SpeechLanguage.AUTO


class AudioControlMessage(BaseModel):
    type: str = Field(pattern="^audio\\.(pause|resume|stop|language)$")
    language: SpeechLanguage | None = None
    reason: str = Field(default="user_stop", pattern="^(user_stop|graceful_complete)$")


class TranscriptSegment(BaseModel):
    """Module 04 -> Module 05 canonical finalized transcript segment."""

    segment_id: str
    protection_session_id: str
    call_id: str | None = None
    source: AudioSourceType
    speaker: str
    text: str
    language: str | None = None
    language_probability: float | None = None
    start_ms: int
    end_ms: int
    quality: str
    is_final: bool = True
    processing_latency_ms: int
    vad_mode: str = "silero"


class ModelReadinessResponse(BaseModel):
    status: str
    model: str
    device: str
    compute_type: str
    vad_available: bool
    error: str | None = None


def speaker_for_source(source: AudioSourceType) -> str:
    """Attribute speaker label strictly by verified stream source, never by content."""
    if source == AudioSourceType.WEBRTC_REMOTE:
        return "caller"
    if source == AudioSourceType.WEBRTC_LOCAL:
        return "elder"
    return "mixed"
