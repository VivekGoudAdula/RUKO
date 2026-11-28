"""Reproducible local training script for Ruko Sense (Module 05)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.sense.classifier.training import train_and_save_classifier  # noqa: E402


def main() -> None:
    metadata = train_and_save_classifier()
    print("Ruko Sense local classifier trained successfully:")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
