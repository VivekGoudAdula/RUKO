"""RUKO Voice — Local Faster-Whisper transcription & quality assessment."""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np

from app.voice.model_manager import model_manager


@dataclass(frozen=True)
class TranscribedChunkResult:
    text: str
    language: str | None
    language_probability: float | None
    quality: str
    inference_ms: int
    total_latency_ms: int


def _is_repetitive_hallucination(text: str) -> bool:
    words = text.lower().split()
    if len(words) >= 6 and len(set(words)) <= 2:
        return True
    return False


def _dedup_prefix_overlap(previous_text: str, current_text: str) -> str:
    """Remove simple 1-3 word boundary repetition against the prior segment."""
    if not previous_text or not current_text:
        return current_text
    prev_words = previous_text.split()
    curr_words = current_text.split()
    for overlap in (3, 2, 1):
        if len(prev_words) >= overlap and len(curr_words) > overlap:
            if [w.lower() for w in prev_words[-overlap:]] == [
                w.lower() for w in curr_words[:overlap]
            ]:
                return " ".join(curr_words[overlap:]).strip()
    return current_text


def transcribe_audio_chunk(
    samples: np.ndarray,
    *,
    language: str,
    captured_monotonic: float,
    previous_text: str = "",
) -> TranscribedChunkResult | None:
    """
    Execute Faster-Whisper synchronously inside a worker thread.
    Consumes the segment generator inside the worker and returns None for silence/noise.
    """
    model = model_manager.get_model()
    if model is None or samples.size == 0:
        return None

    t0 = time.monotonic()
    lang_arg = None if language == "auto" else language

    segments_gen, info = model.transcribe(  # type: ignore[attr-defined]
        samples,
        language=lang_arg,
        task="transcribe",
        beam_size=1,
        vad_filter=False,
        condition_on_previous_text=False,
    )
    segments = list(segments_gen)
    inference_ms = int((time.monotonic() - t0) * 1000)
    total_latency_ms = int((time.monotonic() - captured_monotonic) * 1000)

    kept_texts: list[str] = []
    avg_logprobs: list[float] = []
    no_speech_probs: list[float] = []

    for seg in segments:
        txt = (seg.text or "").strip()
        if not txt:
            continue
        no_speech = float(getattr(seg, "no_speech_prob", 0.0))
        logprob = float(getattr(seg, "avg_logprob", -0.5))
        if no_speech > 0.85 and logprob < -1.2:
            continue
        if _is_repetitive_hallucination(txt):
            continue
        kept_texts.append(txt)
        avg_logprobs.append(logprob)
        no_speech_probs.append(no_speech)

    merged = " ".join(kept_texts).strip()
    merged = _dedup_prefix_overlap(previous_text, merged)
    if not merged:
        return None

    mean_logprob = sum(avg_logprobs) / len(avg_logprobs) if avg_logprobs else -1.0
    max_no_speech = max(no_speech_probs) if no_speech_probs else 0.0
    lang_prob = float(getattr(info, "language_probability", 0.0)) if info else None
    detected_lang = getattr(info, "language", None) if info else None

    if max_no_speech > 0.6 or mean_logprob < -1.1:
        quality = "low_confidence"
    elif lang_prob is not None and lang_prob < 0.5:
        quality = "uncertain"
    else:
        quality = "usable"

    return TranscribedChunkResult(
        text=merged,
        language=detected_lang,
        language_probability=round(lang_prob, 3) if lang_prob is not None else None,
        quality=quality,
        inference_ms=inference_ms,
        total_latency_ms=max(inference_ms, total_latency_ms),
    )
