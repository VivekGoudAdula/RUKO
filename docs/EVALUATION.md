# RUKO — Module 10: Evaluation & Verification Report

## 1. Evaluation Scope & Methodology

Module 10 (`Ruko Evaluation Lab`) freezes feature development and establishes reproducible, non-fabricated benchmarks and release-readiness checks across the RUKO stack:

- **Transcript Benchmark (`scripts/evaluate_sense.py`)**: 200 frozen synthetic multi-turn scenarios (`evaluation/datasets/evaluation.jsonl`: 90 suspected scam, 90 genuine including hard negatives, 20 ambiguous) across `en`, `hi`, `te`, `ta`, `bn` and code-switched Hinglish, verified disjoint from `training.jsonl` and `holdout.jsonl`.
- **Spoken-Audio Benchmark (`scripts/evaluate_audio.py`)**: 10 synthetic English 16 kHz mono PCM16 WAV files generated via Windows `System.Speech` and processed end-to-end through `Faster-Whisper` -> `RukoSenseEngine` -> `InterruptPolicy`.

## 2. Transcript Benchmark Results (`evaluation/results/transcript_metrics.json`)

Evaluated on 180 decisive scenarios (90 scam + 90 genuine) at `2026-11-28T13:26:16Z` (commit `52030c5`, Python 3.13.1, Windows 11, semantic ONNX disabled):

| System | TP | TN | FP | FN | Precision | Recall | F1 | Accuracy | FPR | FNR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Ruko Sense (`elevated` / `high`)** | 82 | 60 | 30 | 8 | 73.2% | 91.1% | 81.2% | 78.9% | 33.3% | 8.9% |
| **Ruko Sense (`high` only)** | 55 | 90 | 0 | 35 | 100.0% | 61.1% | 75.9% | 80.6% | 0.0% | 38.9% |
| **Keyword-Only Baseline** | 33 | 45 | 45 | 57 | 42.3% | 36.7% | 39.3% | 43.3% | 50.0% | 63.3% |

- **Ambiguous Scenarios (20):** 18 `uncertain`, 2 `low`, 0 `escalated`.
- **Sense Processing Latency:** Cold first segment `93.19 ms`, warm median `8.87 ms`, warm p95 `17.33 ms`, max `93.19 ms`.
- **Observed Limitation:** 30 false positives at `elevated` threshold occur predominantly on multilingual hard negatives (fraud-awareness / bank-warning phrases).

## 3. Spoken-Audio Pipeline Results (`evaluation/results/audio_metrics.json`)

- **Speech Source:** Windows `System.Speech` synthetic WAV (16 kHz mono PCM16), English only (`hi`, `te`, `ta`, `bn` audio remains untested due to lack of local regional TTS voices).
- **Total Samples:** 10 (`empty_recognitions = 0`).
- **Mean English WER:** `0.053` (5.3%).
- **Mean STT Inference Latency:** `9604.4 ms` on CPU `Faster-Whisper` (`base`, `int8`).
- **Mean Sense Latency:** `83.6 ms`.

## 4. P0 PDF / UTF-8 Fix & Regression Verification

- **Rescue PDF & UTF-8 Fix:** `backend/tests/test_rescue.py` (`2 passed`) verifies PDF exports via `pypdf.PdfReader` text extraction (confirming secrets/OTPs/PINs are redacted) and validates `GET /api/incidents/{incident_id}/evidence.txt` (`text/plain; charset=utf-8`, `Cache-Control: no-store, private`) for Hindi, Telugu, Tamil, and Bengali script preservation.
- **Frontend Verification:** `tsc --noEmit` (0 errors), `eslint` (0 errors, 0 warnings), `vitest run` (`10` test files, `45` tests passed).
- **File Size Check:** `scripts/check_file_sizes.py` passed (`331` files checked, all within 500 lines).
- **Backend Regression Scope:** `42 passed, 8 failed` across non-WebSocket/non-Voice tests (the 8 failures stemmed from `.ruko_install_key` state after `test_database.py` key-corruption test; `test_capabilities.py` had 2 stale Module 00 assertions; `test_communication.py` hung on WebSocket `TestClient` teardown).

## 5. Audio Asset Licensing Audit (Module 11 Release Blocker)

`git log --stat -n 3 -- frontend/public/audio` returned empty output, confirming the 85 Edge TTS MP3 files (`40` warnings + `45` takeover clips) have **not** entered Git history. Commercial/redistribution rights for Edge TTS output are unverified and remain an explicit **Module 11 release blocker**.
