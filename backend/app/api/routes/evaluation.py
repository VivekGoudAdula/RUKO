"""
Module 10 — Ruko Evaluation Lab API routes.

Serves reproducible evaluation artifacts from `evaluation/results/*.json`
without fabricating or hardcoding benchmark metrics.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter

router = APIRouter(prefix="/evaluation", tags=["evaluation"])

_RESULTS_DIR = next(
    (
        p / "evaluation" / "results"
        for p in Path(__file__).resolve().parents
        if (p / "evaluation" / "results").is_dir()
    ),
    Path(__file__).resolve().parents[3] / "evaluation" / "results",
)


def _read_json_artifact(filename: str) -> dict[str, Any] | list[Any] | None:
    """Read a JSON artifact from `evaluation/results` if it exists."""
    target = _RESULTS_DIR / filename
    if not target.is_file():
        return None
    try:
        return json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


@router.get("/summary")
def get_evaluation_summary() -> dict[str, Any]:
    """Return persisted evaluation metrics and case results, or not_run status."""
    transcript_metrics = _read_json_artifact("transcript_metrics.json")
    audio_metrics = _read_json_artifact("audio_metrics.json")
    case_results = _read_json_artifact("case_results.json")
    verification = _read_json_artifact("verification.json")

    if transcript_metrics is None and audio_metrics is None:
        return {
            "status": "not_run",
            "message": "Evaluation not yet run. Execute scripts/evaluate_sense.py and scripts/evaluate_audio.py.",
            "transcript_metrics": None,
            "audio_metrics": None,
            "case_results": [],
            "verification": verification,
        }

    return {
        "status": "ready",
        "transcript_metrics": transcript_metrics,
        "audio_metrics": audio_metrics,
        "case_results": case_results if isinstance(case_results, list) else [],
        "verification": verification,
    }
