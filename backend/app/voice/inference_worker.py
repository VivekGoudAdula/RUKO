"""RUKO Voice — Bounded thread-pool executor for CPU STT inference."""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from app.voice.transcription import TranscribedChunkResult, transcribe_audio_chunk

_EXECUTOR = ThreadPoolExecutor(max_workers=2, thread_name_prefix="ruko-stt-worker")


async def run_transcription_job(
    samples: np.ndarray,
    *,
    language: str,
    captured_monotonic: float,
    previous_text: str = "",
) -> TranscribedChunkResult | None:
    """Offload CPU-heavy Faster-Whisper inference off the asyncio event loop."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(
        _EXECUTOR,
        lambda: transcribe_audio_chunk(
            samples,
            language=language,
            captured_monotonic=captured_monotonic,
            previous_text=previous_text,
        ),
    )
