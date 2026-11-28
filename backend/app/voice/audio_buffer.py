"""RUKO Voice — Bounded per-stream PCM16 audio buffer with backpressure tracking."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np


@dataclass
class AudioChunk:
    samples: np.ndarray
    start_ms: int
    end_ms: int
    received_monotonic: float


class BoundedAudioBuffer:
    """
    Bounded PCM16-to-Float32 buffer that prioritizes recent speech on overload
    and reports discarded audio frames instead of growing unboundedly.
    """

    def __init__(self, *, sample_rate: int = 16000, max_seconds: int = 15) -> None:
        self.sample_rate = sample_rate
        self.max_samples = sample_rate * max_seconds
        self._chunks: deque[np.ndarray] = deque()
        self._total_samples = 0
        self.processed_samples = 0
        self.dropped_frames = 0

    def push_pcm16(self, pcm_bytes: bytes) -> np.ndarray:
        """Decode little-endian PCM16 mono bytes into float32 [-1, 1] samples."""
        if len(pcm_bytes) % 2 != 0:
            pcm_bytes = pcm_bytes[:-1]
        if not pcm_bytes:
            return np.empty(0, dtype=np.float32)

        int16_arr = np.frombuffer(pcm_bytes, dtype="<i2")
        float_arr = int16_arr.astype(np.float32) / 32768.0

        self._chunks.append(float_arr)
        self._total_samples += float_arr.size

        while self._total_samples > self.max_samples and self._chunks:
            dropped = self._chunks.popleft()
            self._total_samples -= dropped.size
            self.processed_samples += dropped.size
            self.dropped_frames += 1

        return float_arr

    def pop_all(self) -> np.ndarray:
        if not self._chunks:
            return np.empty(0, dtype=np.float32)
        combined = np.concatenate(list(self._chunks))
        self._chunks.clear()
        self._total_samples = 0
        return combined

    def clear(self) -> None:
        self._chunks.clear()
        self._total_samples = 0
