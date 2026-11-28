"""RUKO Sense — Cached reference pattern similarity (optional ONNX semantic support)."""

from __future__ import annotations

import json
import threading

import numpy as np

from app.sense.config import (
    REFERENCE_PATTERNS_PATH,
    SEMANTIC_MAX_REFERENCES,
    SEMANTIC_MODEL_ID,
)
from app.sense.schemas import SemanticSupport
from app.sense.semantic.model_manager import semantic_model_manager

_RISK_GROUPS = {
    "coercive_secrecy",
    "threat_financial_demand",
    "fake_authority_claim",
    "forced_call_continuation",
    "credential_extraction",
    "verification_obstruction",
    "relative_impersonation",
}
_BENIGN_GROUPS = {
    "legitimate_banking_safety",
    "ordinary_family_conversation",
    "fraud_awareness_discussion",
}


class ReferencePatternIndex:
    """Precomputes and caches reference embeddings once when ONNX is available."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._loaded = False
        self._labels: list[str] = []
        self._is_risk: list[bool] = []
        self._embeddings: np.ndarray | None = None

    def _ensure_loaded(self) -> None:
        with self._lock:
            if self._loaded:
                return
            self._loaded = True
            if not REFERENCE_PATTERNS_PATH.exists() or not semantic_model_manager.available:
                return
            with REFERENCE_PATTERNS_PATH.open("r", encoding="utf-8") as fh:
                data: dict[str, list[str]] = json.load(fh)
            texts: list[str] = []
            for group, examples in data.items():
                is_risk = group in _RISK_GROUPS
                if not is_risk and group not in _BENIGN_GROUPS:
                    continue
                for ex in examples:
                    if len(texts) >= SEMANTIC_MAX_REFERENCES:
                        break
                    texts.append(ex)
                    self._labels.append(group)
                    self._is_risk.append(is_risk)
            if texts:
                self._embeddings = semantic_model_manager.encode(texts)


_index = ReferencePatternIndex()


def evaluate_semantic_similarity(text: str) -> SemanticSupport:
    """
    Compute bounded cosine similarity against cached multilingual reference patterns.
    Returns available=False cleanly if the optional ONNX semantic model is absent.
    """
    if not text.strip() or not semantic_model_manager.available:
        return SemanticSupport(available=False, model_id=SEMANTIC_MODEL_ID)

    _index._ensure_loaded()
    if _index._embeddings is None:
        return SemanticSupport(available=False, model_id=SEMANTIC_MODEL_ID)

    vec = semantic_model_manager.encode([text])
    if vec is None:
        return SemanticSupport(available=False, model_id=SEMANTIC_MODEL_ID)

    sims = (_index._embeddings @ vec[0]).tolist()
    top_risk_label: str | None = None
    top_risk_sim = 0.0
    top_benign_label: str | None = None
    top_benign_sim = 0.0

    for label, is_risk, sim in zip(_index._labels, _index._is_risk, sims, strict=True):
        if is_risk and sim > top_risk_sim:
            top_risk_sim = float(sim)
            top_risk_label = label
        elif not is_risk and sim > top_benign_sim:
            top_benign_sim = float(sim)
            top_benign_label = label

    return SemanticSupport(
        available=True,
        model_id=SEMANTIC_MODEL_ID,
        top_risk_pattern=top_risk_label,
        top_risk_similarity=round(top_risk_sim, 3),
        top_benign_pattern=top_benign_label,
        top_benign_similarity=round(top_benign_sim, 3),
    )
