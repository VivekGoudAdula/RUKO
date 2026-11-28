# RUKO Sense (Module 05) — Coercion Intelligence Documentation

## 1. Intelligence Architecture
Ruko Sense subscribes directly to Module 04's `transcript_store.subscribe(callback)` and evaluates finalized `TranscriptSegment`s asynchronously on a bounded `ThreadPoolExecutor(max_workers=2)` without blocking the `/ws/audio/{protection_session_id}` event loop:

1. **Authorization & Generation Check:** Validates active `ProtectionSession`, `protection_monitoring` consent, and session generation token (`SessionLifecycleRegistry`).
2. **Multilingual Text Normalization (`normalization.py`):** NFKC Unicode normalization, Latin lowercasing, banking/authority abbreviation expansion (`otp`, `upi`, `cbi`, `rbi`, `aadhaar`, `anydesk`), currency preservation, and native-script preservation (`en`, `hi`, `te`, `ta`, `bn`). Never strips negation words.
3. **Contextual Safeguards & Behavioural Signal Extraction (`signals/`):** Evaluates negation, safety advice, educational/quoted scam mentions, and independent verification encouragement before extracting anchored `SignalEvidence` across 12 behavioural categories (`authority_claim`, `arrest_threat`, `secrecy`, `urgency`, `money_demand`, `stay_on_line`, `isolation`, `credential_request`, `remote_access_request`, `verification_blocking`, `emotional_manipulation`, `impersonation_claim`).
4. **Local Classifier (`classifier/`):** Scikit-learn `LogisticRegression` trained on TF-IDF character n-grams (`3–5`), word n-grams (`1–2`), and 12+5 structured behavioural/context features. Loaded strictly from `backend/data/sense/sense_classifier.joblib`.
5. **Optional Semantic Support (`semantic/`):** CPU-bounded ONNX MiniLM encoder (`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`). When absent locally, Sense operates cleanly in `degraded` mode via deterministic rules + local classifier.
6. **Temporal Risk Memory (`temporal/`):** Session-isolated 240s rolling signal memory with duplicate segment filtering, per-signal saturation, speaker weighting (`caller` primary, `elder` contextual, `mixed` uncertain), and 120s half-life decay.
7. **Explainable Risk Fusion (`risk/`):** Combines decayed signal weights, multi-signal combination bonuses, contextual safeguards, and bounded classifier/semantic support into a 0–100 heuristic score (`low`: 0–34, `elevated`: 35–69, `high`: 70–100, `uncertain`, `unavailable`).

## 2. Training Dataset & Reproducible Command
- **Dataset:** Synthetic multilingual JSONL (`backend/data/sense/training.jsonl`: 150 examples across 140 `scenario_family` groups; `backend/data/sense/holdout.jsonl`: 20 strictly disjoint unseen `scenario_family` examples across `en`, `hi`, `te`, `ta`, `bn`).
- **Command:** `.\backend\.venv\Scripts\python.exe scripts/train_sense.py`
- **Artifacts:** `backend/data/sense/sense_classifier.joblib` and `backend/data/sense/model_metadata.json`.

## 3. Privacy Cleanup & `audio.stop` Correction
- `audio.stop` defaults to `reason="user_stop"` (immediately bumps session generation, clears `BoundedAudioBuffer`, VAD, `TranscriptStore`, and `TemporalMemoryStore`, cancels pending tasks, and suppresses in-flight inference).
- `reason="graceful_complete"` drains only explicitly authorized completion.
- Consent revocation (`PATCH /api/consents/protection_monitoring` with `granted=false`) and session end/cancel (`POST /api/sessions/{id}/end|cancel`) immediately invoke `sense_engine.clear_session_state(session_id)`.

## 4. Risk Event Contract & Modules 06–07 Boundaries
- **WebSocket (`/ws/audio/{protection_session_id}`):** Emits `sense.status`, `risk.updated`, and `risk.escalated` (deduplicated) to authorized stream owners.
- **REST API:** `GET /api/sense/status`, `GET /api/sense/sessions/{session_id}/risk`, and `POST /api/sense/analyze` (authenticated, rate-limited, disabled in `production`).
- **Internal Subscriber (`sense_events.subscribe`):** Publishes `RiskEvent(event_type, assessment, authorized)` carrying `risk_level`, `signals`, `evidence`, `recommended_action`, `preferred_warning_language`, `protection_session_id`, `call_id`, and `dedup_key` for Module 06 (spoken intervention) and Module 07 (permission-filtered guardian alerts).

## 5. Known Limitations
- Heuristic scores and synthetic classifier outputs are supporting indicators, not calibrated fraud probabilities or proof of caller identity.
- Optional ONNX MiniLM semantic model is not bundled by default to preserve CPU/RAM alongside Faster-Whisper.
