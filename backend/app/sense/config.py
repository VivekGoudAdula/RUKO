"""RUKO Sense — Configurable weights, thresholds, and retention windows."""

from __future__ import annotations

from pathlib import Path

ENGINE_VERSION = "sense-v1"

BACKEND_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = BACKEND_ROOT / "data" / "sense"
CLASSIFIER_ARTIFACT_PATH = DATA_DIR / "sense_classifier.joblib"
MODEL_METADATA_PATH = DATA_DIR / "model_metadata.json"
REFERENCE_PATTERNS_PATH = DATA_DIR / "reference_patterns" / "patterns.json"
SIGNALS_RESOURCES_DIR = Path(__file__).resolve().parent / "signals" / "resources"

TRANSCRIPT_CONTEXT_WINDOW_SECONDS = 60.0
TEMPORAL_MEMORY_RETENTION_SECONDS = 240.0
TEMPORAL_HALF_LIFE_SECONDS = 120.0
MAX_SEGMENTS_PER_SESSION = 32
MAX_EVIDENCE_ITEMS = 16

# Initial heuristic weights (not calibrated probabilities; configurable).
SIGNAL_WEIGHTS: dict[str, int] = {
    "authority_claim": 15,
    "arrest_threat": 25,
    "secrecy": 25,
    "urgency": 15,
    "money_demand": 30,
    "stay_on_line": 15,
    "isolation": 25,
    "credential_request": 30,
    "remote_access_request": 30,
    "verification_blocking": 25,
    "emotional_manipulation": 15,
    "impersonation_claim": 15,
}

# Risk level thresholds (0-100 heuristic indicator).
THRESHOLD_ELEVATED = 35
THRESHOLD_HIGH = 70

# Optional semantic model (CPU-bounded ONNX, degrades cleanly if not cached locally).
SEMANTIC_MODEL_ID = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
SEMANTIC_MAX_TEXT_CHARS = 320
SEMANTIC_MAX_REFERENCES = 40
