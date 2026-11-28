"""RUKO Voice — Silero VAD per-stream speech segmentation with degraded fallback."""

from __future__ import annotations

import threading
import time
from collections import deque
from dataclasses import dataclass

import numpy as np

_VAD_LOCK = threading.Lock()
_SHARED_VAD_MODEL: object | None = None
_VAD_LOAD_FAILED = False


def get_shared_vad_model() -> object | None:
    """Load Faster-Whisper's bundled Silero ONNX VAD model once."""
    global _SHARED_VAD_MODEL, _VAD_LOAD_FAILED
    if _SHARED_VAD_MODEL is not None or _VAD_LOAD_FAILED:
        return _SHARED_VAD_MODEL
    with _VAD_LOCK:
        if _SHARED_VAD_MODEL is not None or _VAD_LOAD_FAILED:
            return _SHARED_VAD_MODEL
        try:
            from faster_whisper.vad import get_vad_model

            _SHARED_VAD_MODEL = get_vad_model()
        except Exception:
            _VAD_LOAD_FAILED = True
            _SHARED_VAD_MODEL = None
    return _SHARED_VAD_MODEL


@dataclass
class SpeechSegmentReady:
    samples: np.ndarray
    start_ms: int
    end_ms: int
    captured_monotonic: float
    vad_mode: str


class StreamVadSegmenter:
    """
    Independent per-stream Silero VAD segmenter.

    - Expected Silero window: 512 samples (32 ms at 16 kHz).
    - Preserves 300 ms pre-roll, 250 ms minimum speech, 500 ms trailing silence,
      and splits at `max_chunk_seconds` (default 5.0 s).
    - Falls back to fixed 3.0 s windows (`degraded`) if VAD ONNX is unavailable.
    """

    WINDOW_SAMPLES = 512

    def __init__(
        self,
        *,
        sample_rate: int = 16000,
        threshold: float = 0.5,
        min_speech_ms: int = 250,
        min_silence_ms: int = 500,
        max_chunk_seconds: float = 5.0,
    ) -> None:
        self.sample_rate = sample_rate
        self.threshold = threshold
        self.min_speech_samples = int(sample_rate * (min_speech_ms / 1000.0))
        self.min_silence_samples = int(sample_rate * (min_silence_ms / 1000.0))
        self.max_chunk_samples = int(sample_rate * max_chunk_seconds)
        self.preroll_windows = max(1, int((0.3 * sample_rate) / self.WINDOW_SAMPLES))

        self._vad_model = get_shared_vad_model()
        self.vad_available = self._vad_model is not None

        self._pending_tail = np.empty(0, dtype=np.float32)
        self._preroll: deque[np.ndarray] = deque(maxlen=self.preroll_windows)
        self._speech_frames: list[np.ndarray] = []
        self._speech_sample_count = 0
        self._silence_sample_count = 0
        self._in_speech = False
        self._stream_sample_cursor = 0
        self._segment_start_sample = 0
        self._segment_start_monotonic = 0.0

    def reset(self) -> None:
        self._pending_tail = np.empty(0, dtype=np.float32)
        self._preroll.clear()
        self._speech_frames.clear()
        self._speech_sample_count = 0
        self._silence_sample_count = 0
        self._in_speech = False

    def feed(self, float_samples: np.ndarray) -> tuple[bool, list[SpeechSegmentReady]]:
        """
        Feed mono 16kHz float32 samples.
        Returns (currently_in_speech, list_of_completed_segments).
        """
        if float_samples.size == 0:
            return self._in_speech, []

        if self._pending_tail.size > 0:
            buf = np.concatenate([self._pending_tail, float_samples])
        else:
            buf = float_samples

        segments: list[SpeechSegmentReady] = []
        offset = 0

        if not self.vad_available:
            # Degraded fixed-window fallback (3.0s) when VAD ONNX is unavailable.
            fallback_samples = self.sample_rate * 3
            if self._speech_sample_count == 0:
                self._segment_start_sample = self._stream_sample_cursor
                self._segment_start_monotonic = time.monotonic()
            self._speech_frames.append(buf)
            self._speech_sample_count += buf.size
            self._stream_sample_cursor += buf.size
            self._pending_tail = np.empty(0, dtype=np.float32)
            if self._speech_sample_count >= fallback_samples:
                segments.append(self._finalize_segment(vad_mode="degraded_fixed_window"))
            return False, segments

        # Process 512-sample windows with Silero VAD.
        while offset + self.WINDOW_SAMPLES <= buf.size:
            win = buf[offset : offset + self.WINDOW_SAMPLES]
            offset += self.WINDOW_SAMPLES
            prob = self._score_window(win)
            is_speech = prob >= self.threshold

            if is_speech:
                if not self._in_speech:
                    self._in_speech = True
                    self._silence_sample_count = 0
                    self._segment_start_sample = max(
                        0, self._stream_sample_cursor - len(self._preroll) * self.WINDOW_SAMPLES
                    )
                    self._segment_start_monotonic = time.monotonic()
                    self._speech_frames.extend(self._preroll)
                    self._speech_sample_count += sum(f.size for f in self._preroll)
                    self._preroll.clear()
                self._speech_frames.append(win)
                self._speech_sample_count += win.size
                self._silence_sample_count = 0
            elif self._in_speech:
                self._speech_frames.append(win)
                self._speech_sample_count += win.size
                self._silence_sample_count += win.size

                if self._silence_sample_count >= self.min_silence_samples:
                    if self._speech_sample_count >= self.min_speech_samples:
                        segments.append(self._finalize_segment(vad_mode="silero"))
                    else:
                        self._discard_segment()
            else:
                self._preroll.append(win)

            self._stream_sample_cursor += win.size

            if self._in_speech and self._speech_sample_count >= self.max_chunk_samples:
                segments.append(self._finalize_segment(vad_mode="silero"))
                self._segment_start_sample = self._stream_sample_cursor
                self._segment_start_monotonic = time.monotonic()

        self._pending_tail = buf[offset:]
        return self._in_speech, segments

    def flush(self) -> SpeechSegmentReady | None:
        """Flush any buffered speech when monitoring stops or pauses."""
        if self._speech_sample_count >= self.min_speech_samples:
            return self._finalize_segment(
                vad_mode="silero" if self.vad_available else "degraded_fixed_window"
            )
        self._discard_segment()
        return None

    def _score_window(self, win: np.ndarray) -> float:
        assert self._vad_model is not None
        probs = self._vad_model(win)  # type: ignore[operator]
        return float(np.asarray(probs).reshape(-1)[0])

    def _finalize_segment(self, *, vad_mode: str) -> SpeechSegmentReady:
        audio = np.concatenate(self._speech_frames)
        start_ms = int((self._segment_start_sample / self.sample_rate) * 1000)
        end_ms = int((self._stream_sample_cursor / self.sample_rate) * 1000)
        captured = self._segment_start_monotonic or time.monotonic()
        self._discard_segment()
        return SpeechSegmentReady(
            samples=audio,
            start_ms=start_ms,
            end_ms=max(start_ms, end_ms),
            captured_monotonic=captured,
            vad_mode=vad_mode,
        )

    def _discard_segment(self) -> None:
        self._speech_frames.clear()
        self._speech_sample_count = 0
        self._silence_sample_count = 0
        self._in_speech = False
