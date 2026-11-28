"""RUKO Sense — Reproducible local classifier training & dataset validation."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import joblib
from sklearn.linear_model import LogisticRegression

from app.sense.classifier.features import SenseFeaturePipeline
from app.sense.config import CLASSIFIER_ARTIFACT_PATH, DATA_DIR, ENGINE_VERSION, MODEL_METADATA_PATH

VALID_LABELS = {"suspected_scam", "genuine", "ambiguous"}


def load_jsonl_dataset(path: Path) -> list[dict]:
    records: list[dict] = []
    with path.open("r", encoding="utf-8") as fh:
        for line_no, raw in enumerate(fh, start=1):
            line = raw.strip()
            if not line:
                continue
            item = json.loads(line)
            for key in ("id", "scenario_family", "language", "text", "label", "split"):
                if key not in item:
                    raise ValueError(f"{path.name}:{line_no} missing required key '{key}'")
            if item["label"] not in VALID_LABELS:
                raise ValueError(f"{path.name}:{line_no} invalid label {item['label']!r}")
            records.append(item)
    return records


def train_and_save_classifier(
    *,
    train_path: Path | None = None,
    holdout_path: Path | None = None,
) -> dict:
    """
    Validate dataset split isolation by scenario_family, train LogisticRegression
    exclusively on the training split, and persist the trusted artifact + metadata.
    """
    train_file = train_path or (DATA_DIR / "training.jsonl")
    holdout_file = holdout_path or (DATA_DIR / "holdout.jsonl")

    train_rows = load_jsonl_dataset(train_file)
    holdout_rows = load_jsonl_dataset(holdout_file)

    train_families = {r["scenario_family"] for r in train_rows}
    holdout_families = {r["scenario_family"] for r in holdout_rows}
    overlap = train_families & holdout_families
    if overlap:
        raise ValueError(f"Scenario-family leakage between train and holdout: {sorted(overlap)}")

    texts = [r["text"] for r in train_rows]
    labels = [r["label"] for r in train_rows]

    pipeline = SenseFeaturePipeline()
    x_train = pipeline.fit_transform(texts)
    clf = LogisticRegression(
        class_weight="balanced",
        max_iter=1000,
        C=1.5,
        random_state=42,
    )
    clf.fit(x_train, labels)

    CLASSIFIER_ARTIFACT_PATH.parent.mkdir(parents=True, exist_ok=True)
    bundle = {
        "engine_version": ENGINE_VERSION,
        "dataset_version": "synthetic-v1",
        "pipeline": pipeline,
        "classifier": clf,
        "classes": list(clf.classes_),
    }
    joblib.dump(bundle, CLASSIFIER_ARTIFACT_PATH, compress=3)

    metadata = {
        "engine_version": ENGINE_VERSION,
        "dataset_version": "synthetic-v1",
        "synthetic_dataset": True,
        "trained_at_utc": datetime.now(UTC).isoformat(),
        "train_examples": len(train_rows),
        "holdout_examples": len(holdout_rows),
        "train_scenario_families": len(train_families),
        "holdout_scenario_families": len(holdout_families),
        "classes": list(clf.classes_),
        "model_type": "LogisticRegression(TF-IDF char_wb 3-5 + word 1-2 + 12 behavioural signals)",
    }
    with MODEL_METADATA_PATH.open("w", encoding="utf-8") as fh:
        json.dump(metadata, fh, indent=2)
    return metadata
