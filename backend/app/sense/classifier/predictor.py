"""RUKO Sense — Trusted local classifier loader & predictor."""

from __future__ import annotations

import threading

import joblib

from app.sense.config import CLASSIFIER_ARTIFACT_PATH, ENGINE_VERSION
from app.sense.schemas import ClassifierSupport


class ClassifierPredictor:
    """
    Loads the local scikit-learn artifact strictly from CLASSIFIER_ARTIFACT_PATH.
    Never deserializes user-supplied paths; degrades cleanly if missing/incompatible.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._loaded = False
        self._bundle: dict | None = None
        self._error: str | None = None

    def ensure_loaded(self) -> bool:
        with self._lock:
            if self._loaded:
                return self._bundle is not None
            self._loaded = True
            if not CLASSIFIER_ARTIFACT_PATH.exists():
                self._error = "Classifier artifact missing; deterministic rule fallback active."
                return False
            try:
                bundle = joblib.load(CLASSIFIER_ARTIFACT_PATH)
                if not isinstance(bundle, dict) or bundle.get("engine_version") != ENGINE_VERSION:
                    self._error = "Incompatible classifier artifact version."
                    return False
                self._bundle = bundle
                return True
            except Exception as exc:
                self._error = f"Classifier load failed: {type(exc).__name__}"
                return False

    @property
    def is_loaded(self) -> bool:
        return self.ensure_loaded()

    def predict(self, text: str) -> ClassifierSupport:
        if not text.strip() or not self.ensure_loaded() or self._bundle is None:
            return ClassifierSupport(available=False, predicted_label="unavailable")

        pipeline = self._bundle["pipeline"]
        clf = self._bundle["classifier"]
        classes: list[str] = self._bundle["classes"]
        feats = pipeline.transform([text])
        probs = clf.predict_proba(feats)[0]
        score_map = {cls_name: float(p) for cls_name, p in zip(classes, probs, strict=True)}
        best_label = max(score_map, key=lambda k: score_map[k])

        return ClassifierSupport(
            available=True,
            predicted_label=best_label,  # type: ignore[arg-type]
            scam_score=round(score_map.get("suspected_scam", 0.0), 3),
            genuine_score=round(score_map.get("genuine", 0.0), 3),
            ambiguous_score=round(score_map.get("ambiguous", 0.0), 3),
        )


classifier_predictor = ClassifierPredictor()
