"""RUKO Sense — Temporal decay helper for conversational signal persistence."""

from __future__ import annotations

import math

from app.sense.config import TEMPORAL_HALF_LIFE_SECONDS


def compute_decay_factor(
    age_seconds: float, half_life_seconds: float = TEMPORAL_HALF_LIFE_SECONDS
) -> float:
    """
    Smooth exponential decay: temporary silences do not erase recent warnings,
    while older signals gradually fade over the 2-4 minute retention window.
    """
    if age_seconds <= 0.0:
        return 1.0
    if half_life_seconds <= 0.0:
        return 0.0
    return math.pow(0.5, age_seconds / half_life_seconds)
