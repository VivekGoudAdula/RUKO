"""Reproducible transcript-level benchmark runner for Ruko Sense (Module 10)."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import time
import uuid
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.sense.classifier.predictor import classifier_predictor  # noqa: E402
from app.sense.config import CLASSIFIER_ARTIFACT_PATH, ENGINE_VERSION  # noqa: E402
from app.sense.normalization import normalize_text  # noqa: E402
from app.sense.risk.scoring import fuse_risk_assessment  # noqa: E402
from app.sense.schemas import RiskLevel  # noqa: E402
from app.sense.semantic.model_manager import semantic_model_manager  # noqa: E402
from app.sense.semantic.similarity import evaluate_semantic_similarity  # noqa: E402
from app.sense.signals.context import analyze_context  # noqa: E402
from app.sense.signals.extractor import extract_behavioural_signals  # noqa: E402
from app.sense.temporal.memory import TemporalMemoryStore  # noqa: E402

DATASET_PATH = ROOT / "evaluation" / "datasets" / "evaluation.jsonl"
RESULTS_DIR = ROOT / "evaluation" / "results"
REPORT_PATH = ROOT / "evaluation" / "report.md"

KEYWORD_BASELINE_TERMS = (
    "otp", "pin", "password", "cbi", "rbi", "police", "arrest", "digital arrest",
    "transfer", "upi", "anydesk", "teamviewer", "secret", "urgent", "immediately",
    "ओटीपी", "पिन", "पुलिस", "गिरफ्तार", "डिजिटल अरेस्ट", "पैसे",
    "ఓటీపీ", "పిన్", "పోలీస్", "అరెస్ట్", "డబ్బులు",
    "ஓடிபி", "பின்", "போலீஸ்", "கைது", "பணம்",
    "ওটিপি", "পিন", "পুলিশ", "গ্রেপ্তার", "টাকা",
)


def _sha256(path: Path) -> str:
    if not path.exists():
        return "missing"
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _git_rev() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        return "unknown"


def _keyword_baseline_predict(full_text: str) -> bool:
    low = full_text.lower()
    hits = sum(1 for kw in KEYWORD_BASELINE_TERMS if kw in low)
    return hits >= 2


def _compute_prf(tp: int, tn: int, fp: int, fn: int) -> dict:
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    acc = (tp + tn) / (tp + tn + fp + fn) if (tp + tn + fp + fn) > 0 else 0.0
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0
    return {
        "tp": tp, "tn": tn, "fp": fp, "fn": fn,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "accuracy": round(acc, 4),
        "fpr": round(fpr, 4),
        "fnr": round(fnr, 4),
    }


def main() -> None:
    classifier_predictor.ensure_loaded()
    sem_available = semantic_model_manager.available

    rows = [json.loads(line) for line in DATASET_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    mem = TemporalMemoryStore()

    latencies_ms: list[float] = []
    case_results: list[dict] = []

    sense_counts = {"tp": 0, "tn": 0, "fp": 0, "fn": 0, "uncertain_on_scam": 0, "uncertain_on_genuine": 0}
    high_only_counts = {"tp": 0, "tn": 0, "fp": 0, "fn": 0}
    base_counts = {"tp": 0, "tn": 0, "fp": 0, "fn": 0}
    ambig_stats = {"total": 0, "uncertain": 0, "low": 0, "escalated": 0}
    by_lang: dict[str, dict[str, int]] = defaultdict(lambda: {"tp": 0, "tn": 0, "fp": 0, "fn": 0, "total": 0})
    by_cat: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "detected": 0})

    for row in rows:
        ps_id = f"eval-{row['case_id']}-{uuid.uuid4().hex[:8]}"
        final_assessment = None
        case_t0 = time.monotonic()

        context_texts: list[str] = []
        for s_idx, seg in enumerate(row["segments"]):
            t0 = time.monotonic()
            norm = normalize_text(seg["text"])
            ctx = analyze_context(norm.normalized)
            ev = extract_behavioural_signals(
                norm=norm,
                ctx=ctx,
                segment_id=f"{row['case_id']}-s{s_idx}",
                speaker=seg["speaker"],
                language=row["language"],
                start_ms=seg["start_ms"],
                end_ms=seg["end_ms"],
            )
            context_texts.append(seg["text"])
            ctx_joined = " ".join(context_texts[-4:])
            clf_sup = classifier_predictor.predict(ctx_joined)
            sem_sup = evaluate_semantic_similarity(ctx_joined)

            decayed, recent_ev = mem.record_segment_signals(
                protection_session_id=ps_id,
                segment_id=f"{row['case_id']}-s{s_idx}",
                speaker=seg["speaker"],
                quality="usable",
                evidence_items=ev,
            )
            seg_lat = (time.monotonic() - t0) * 1000.0
            latencies_ms.append(seg_lat)

            final_assessment = fuse_risk_assessment(
                protection_session_id=ps_id,
                call_id=None,
                speaker=seg["speaker"],
                quality="usable",
                preferred_warning_language="en-IN",
                decayed_signals=decayed,
                recent_evidence=recent_ev,
                context_codes=ctx.context_codes,
                classifier_support=clf_sup,
                semantic_support=sem_sup,
                processing_latency_ms=int(round(seg_lat)),
            )
            mem.update_assessment(ps_id, final_assessment)

        mem.clear_session(ps_id)
        assert final_assessment is not None
        case_ms = round((time.monotonic() - case_t0) * 1000.0, 2)

        gt = row["ground_truth"]
        pred_elev_or_high = final_assessment.risk_level in (RiskLevel.ELEVATED, RiskLevel.HIGH)
        pred_high = final_assessment.risk_level == RiskLevel.HIGH
        base_pred = _keyword_baseline_predict(" ".join(s["text"] for s in row["segments"]))
        lang = row["language"]

        if gt == "ambiguous":
            ambig_stats["total"] += 1
            if final_assessment.risk_level == RiskLevel.UNCERTAIN:
                ambig_stats["uncertain"] += 1
            elif final_assessment.risk_level == RiskLevel.LOW:
                ambig_stats["low"] += 1
            else:
                ambig_stats["escalated"] += 1
        elif gt == "suspected_scam":
            by_lang[lang]["total"] += 1
            by_cat[row["category"]]["total"] += 1
            if pred_elev_or_high:
                sense_counts["tp"] += 1
                by_lang[lang]["tp"] += 1
                by_cat[row["category"]]["detected"] += 1
            else:
                sense_counts["fn"] += 1
                by_lang[lang]["fn"] += 1
                if final_assessment.risk_level == RiskLevel.UNCERTAIN:
                    sense_counts["uncertain_on_scam"] += 1
            if pred_high:
                high_only_counts["tp"] += 1
            else:
                high_only_counts["fn"] += 1
            if base_pred:
                base_counts["tp"] += 1
            else:
                base_counts["fn"] += 1
        else:  # genuine
            by_lang[lang]["total"] += 1
            if pred_elev_or_high:
                sense_counts["fp"] += 1
                by_lang[lang]["fp"] += 1
            else:
                sense_counts["tn"] += 1
                by_lang[lang]["tn"] += 1
                if final_assessment.risk_level == RiskLevel.UNCERTAIN:
                    sense_counts["uncertain_on_genuine"] += 1
            if pred_high:
                high_only_counts["fp"] += 1
            else:
                high_only_counts["tn"] += 1
            if base_pred:
                base_counts["fp"] += 1
            else:
                base_counts["tn"] += 1

        case_results.append(
            {
                "case_id": row["case_id"],
                "language": lang,
                "category": row["category"],
                "ground_truth": gt,
                "text_preview": row["segments"][0]["text"][:140],
                "actual_level": final_assessment.risk_level.value,
                "risk_score": final_assessment.risk_score,
                "signals": [s.value for s in final_assessment.signals],
                "explanation": final_assessment.explanation,
                "processing_ms": case_ms,
            }
        )

    warm_lats = sorted(latencies_ms[1:]) if len(latencies_ms) > 1 else latencies_ms
    p95_idx = min(len(warm_lats) - 1, int(0.95 * len(warm_lats)))

    metrics = {
        "evaluation_timestamp_utc": datetime.now(UTC).isoformat(),
        "dataset_path": "evaluation/datasets/evaluation.jsonl",
        "dataset_sha256": _sha256(DATASET_PATH),
        "model_artifact_sha256": _sha256(CLASSIFIER_ARTIFACT_PATH),
        "git_revision": _git_rev(),
        "engine_version": ENGINE_VERSION,
        "classifier_loaded": classifier_predictor.is_loaded,
        "semantic_available": sem_available,
        "environment": {
            "os": platform.platform(),
            "python": platform.python_version(),
            "cpu_count": os.cpu_count(),
        },
        "counts": {
            "total_cases": len(rows),
            "suspected_scam": sum(1 for r in rows if r["ground_truth"] == "suspected_scam"),
            "genuine": sum(1 for r in rows if r["ground_truth"] == "genuine"),
            "ambiguous": sum(1 for r in rows if r["ground_truth"] == "ambiguous"),
        },
        "sense_elevated_or_high": _compute_prf(
            sense_counts["tp"], sense_counts["tn"], sense_counts["fp"], sense_counts["fn"]
        ),
        "sense_high_only": _compute_prf(
            high_only_counts["tp"], high_only_counts["tn"], high_only_counts["fp"], high_only_counts["fn"]
        ),
        "keyword_baseline": _compute_prf(
            base_counts["tp"], base_counts["tn"], base_counts["fp"], base_counts["fn"]
        ),
        "ambiguous_breakdown": ambig_stats,
        "uncertain_counts": {
            "uncertain_on_scam": sense_counts["uncertain_on_scam"],
            "uncertain_on_genuine": sense_counts["uncertain_on_genuine"],
        },
        "per_language": {
            k: {**_compute_prf(v["tp"], v["tn"], v["fp"], v["fn"]), "total": v["total"]}
            for k, v in sorted(by_lang.items())
        },
        "per_category": dict(sorted(by_cat.items())),
        "latency_ms": {
            "cold_first_segment_ms": round(latencies_ms[0], 2) if latencies_ms else 0.0,
            "warm_median_ms": round(statistics.median(warm_lats), 2) if warm_lats else 0.0,
            "warm_p95_ms": round(warm_lats[p95_idx], 2) if warm_lats else 0.0,
            "max_ms": round(max(latencies_ms), 2) if latencies_ms else 0.0,
        },
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "transcript_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    (RESULTS_DIR / "case_results.json").write_text(
        json.dumps(case_results[:40], ensure_ascii=False, indent=2), encoding="utf-8"
    )

    report_md = [
        "# RUKO Evaluation Lab — Transcript Benchmark Report",
        f"- **Timestamp (UTC):** {metrics['evaluation_timestamp_utc']}",
        f"- **Dataset SHA-256:** `{metrics['dataset_sha256']}` ({metrics['counts']['total_cases']} synthetic scenarios)",
        f"- **Model SHA-256:** `{metrics['model_artifact_sha256']}` (`semantic_available={sem_available}`)",
        "",
        "## Detection Performance (Elevated or High)",
        f"- **Ruko Sense:** P={metrics['sense_elevated_or_high']['precision']}, R={metrics['sense_elevated_or_high']['recall']}, F1={metrics['sense_elevated_or_high']['f1']}, FPR={metrics['sense_elevated_or_high']['fpr']}",
        f"- **Keyword Baseline:** P={metrics['keyword_baseline']['precision']}, R={metrics['keyword_baseline']['recall']}, F1={metrics['keyword_baseline']['f1']}, FPR={metrics['keyword_baseline']['fpr']}",
        "",
        "## Latency",
        f"- Cold first segment: `{metrics['latency_ms']['cold_first_segment_ms']} ms`",
        f"- Warm median: `{metrics['latency_ms']['warm_median_ms']} ms`, P95: `{metrics['latency_ms']['warm_p95_ms']} ms`",
    ]
    REPORT_PATH.write_text("\n".join(report_md), encoding="utf-8")
    print(json.dumps(metrics["sense_elevated_or_high"], indent=2))
    print("Baseline:", json.dumps(metrics["keyword_baseline"], indent=2))


if __name__ == "__main__":
    main()
