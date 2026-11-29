# RUKO — Project Status

**Current Version:** `0.1.0`  
**Active Product Phase:** Round 2 — RUKO Core (`RUKO_PRODUCT_PHASE=2`, default)  
**Active Module:** Module 10 — Ruko Evaluation Lab (Complete & Stabilized)  
**Overall Readiness:** Modules 00–10 implemented; Round 2 exposes core protection (`Listen, Understand, Warn, Report`), while Round 3 features (`Connect, Family Intervention, Authorized Voice Takeover`) are preserved and gated behind `RUKO_PRODUCT_PHASE=3`. Pending: live multi-context browser WebRTC E2E and Module 11 audio licensing clearance.

---

## Product Phase Gating

- **Round 2 — Active Release (Default, `RUKO_PRODUCT_PHASE=2`)**: Incoming-call screening, protected WebRTC calling, standalone speakerphone monitoring, multilingual speech recognition, coercion detection, spoken safety warnings to the elder, incident reporting & PDF export, Evaluation Lab, and essential account/accessibility settings.
- **Round 3 — Future Release (`RUKO_PRODUCT_PHASE=3`)**: Guardian account experience, guardian pairing, guardian dashboard, automatic family alerts, guardian acknowledgement & safety checks, AI answering suspicious callers, and outgoing voice-track replacement. All Round 3 backend services, models, tests, and frontend components are preserved and reactivatable via configuration.

---

## Module Status Summary

| Module | Name | Status | Notes |
|---|---|---|---|
| 00 | Project Foundation | Implemented | Approved baseline (`fa2c88f`). |
| 01 | Design System & Application Shell | Implemented | Approved baseline (`164b612`, `5e93366`). |
| 02 | Sessions, Identity & Security | Implemented | SQLite + Alembic, Argon2id auth, `HttpOnly` cookies, CSRF/Origin, two-stage guardian pairing, masked trusted contacts, consent ledger, protection sessions. |
| 03 | Ruko Screen & Communication | Implemented | Authenticated `/ws/communication` signaling, native WebRTC audio-only P2P calling, local trusted-contact call screening, `/caller` demo console, incoming-call overlay, `/call/:callId`. |
| 04 | Ruko Voice | Implemented | `AudioWorklet` 16 kHz PCM16 capture, `/ws/audio/{protection_session_id}`, Silero VAD, shared CPU `Faster-Whisper` (`base`, `int8`), Mode A (WebRTC) + Mode B (`/protect/listen` two-device speakerphone), 5-locale + `auto` speech selector, Module 05 `TranscriptSegment` dispatcher. |
| 05 | Ruko Sense | Implemented | Hybrid multilingual coercion engine (`normalization`, 12 behavioural signals + contextual false-positive safeguards, Scikit-learn char/word TF-IDF + LogisticRegression classifier, optional ONNX semantic encoder, 240s session-isolated temporal memory, explainable 0–100 risk fusion, `/ws/audio` + `/api/sense/*`, `LiveRiskPanel` on `/call/:callId` & `/protect/listen`, 5-locale `sense` i18n, privacy cleanup on `user_stop`/revocation). |
| 06 | Ruko Interrupt | Implemented | Session-scoped state machine, deterministic safety-policy engine, 5-locale warning library + 40 bundled MP3 assets, `speechSynthesis` fallback, cooldown/dedup scheduler, WebRTC volume ducking + speakerphone echo-gate, `/ws/audio` + `/api/interrupt/*`, `InterventionPanel` on `/call/:callId` & `/protect/listen`. |
| 07 | Ruko Guardian | Implemented | Persistent `guardian_alerts`, `guardian_alert_deliveries`, `safety_checks`, `guardian_timeline_events` (`0003_module_07_guardian`), `/ws/guardian` multi-tab delivery & receipts, 30s secondary escalation, live `/guardian` dashboard & `/guardian/alerts/:alertId`, elder `FamilySupportPanel` & `SafetyCheckDialog` on `/call/:callId` & `/protect/listen`, 5-locale `guardian` i18n. |
| 08 | Ruko Takeover | Implemented | Elder-only call-scoped authorization (`speak_only` / `speak_and_end_call`), `RTCRtpSender.replaceTrack()` synthetic `AudioContext` output + mute-state preservation, 9 restricted intents × 5 locales (45 bundled MP3s), 30s / 2-response bounded dialogue engine, cancellation & restoration, `TakeoverPanel` on `/call/:callId` + speakerphone notice on `/protect/listen`. |
| 09 | Ruko Rescue | Implemented | Consent-gated `evidence_collector`, centralized sensitive-data redaction (`redaction.py`), `incidents` / `incident_evidence` / `incident_reports` (`0004_module_09_rescue`), deterministic complaint draft, ReportLab A4 PDF export (`/api/incidents/{id}/report.pdf`), `/protect/incidents*` UI, `1930` / `cybercrime.gov.in` guidance, 5-locale `rescue` i18n. |
| 10 | Ruko Evaluation Lab | Implemented | Frozen 200-scenario multilingual dataset (`evaluation/datasets/evaluation.jsonl`), `evaluate_sense.py` + `evaluate_audio.py`, `/api/evaluation/summary` + `/evaluation` dashboard, Rescue `pypdf` PDF & UTF-8 `/evidence.txt` export, Edge TTS audio licensing blocker documented. |
| 11 | Production Packaging & Submission | Pending | — |

---

## Implemented Endpoints

- `GET /api/health` — Returns service liveness, version, mode, and UTC timestamp.
- `GET /api/capabilities` — Returns the 18-entry capability registry (`backend_api`, `database_persistence`, `authentication_sessions`, `guardian_pairing`, `trusted_contacts`, `consent_management`, `protection_session_lifecycle` = `available`; all future modules = `not_implemented`).
- `GET /docs`, `GET /openapi.json` — FastAPI interactive API documentation (when `RUKO_ENABLE_API_DOCS=true`).
- `/api/auth/*`, `/api/users/me` — Registration, login, current user, CSRF token, profile update, logout, logout-all.
- `/api/guardians/invites`, `/api/guardians/pair`, `/api/guardians/links/*` — Two-stage pairing, approval/rejection, permission scopes, revocation.
- `/api/trusted-contacts/*` — E.164 normalization, keyed HMAC fingerprint, masked phone CRUD.
- `/api/consents/*` — Opt-in consent states and append-only consent history.
- `/api/sessions/*` — Deterministic protection session lifecycle and authorized participant join/leave.

- `GET /api/evaluation/summary` — Serves persisted Module 10 evaluation artifacts (`transcript_metrics.json`, `audio_metrics.json`, `case_results.json`, `verification.json`).
- `GET /api/incidents/{incident_id}/evidence.txt` — Exports redacted UTF-8 plain-text evidence (supporting Hindi, Telugu, Tamil, Bengali scripts alongside PDF export).

## Implemented Frontend Routes

- `/` — Light-theme RUKO landing page with live backend status summary.
- `/login`, `/register` — HttpOnly cookie sign-in and Elder/Guardian registration.
- `/protect`, `/protect/family`, `/protect/contacts`, `/protect/sessions/:sessionId` — Elder protection home, guardian pairing/approvals, masked trusted contacts, and protection session lifecycle.
- `/guardian`, `/guardian/connect` — Guardian dashboard and pairing code redemption.
- `/settings/profile`, `/settings/privacy`, `/settings/accessibility` — Profile/logout-all, opt-in consent & history, and accessibility preferences.
- `/system` — System diagnostics page displaying live `/api/health` and `/api/capabilities` data.
- `/evaluation` — Module 10 Evaluation Lab dashboard displaying real benchmark metrics and case-level inspection.
- `/ui-preview` — Developer component and layout preview route (build-time gated via `VITE_ENABLE_UI_PREVIEW`).
- `*` — Accessible 404 Not Found page.
