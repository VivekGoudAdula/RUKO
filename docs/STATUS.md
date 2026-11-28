# RUKO — Project Status

**Current Version:** `0.1.0`  
**Active Module:** Module 07 — Ruko Guardian  
**Overall Readiness:** Modules 00–07 implemented (accelerated development mode; comprehensive E2E/Axe/Docker verification deferred to Module 10/11).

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
| 08 | Ruko Takeover | Pending | — |
| 09 | Ruko Rescue | Pending | — |
| 10 | Ruko Evaluation Lab | Pending | — |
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

## Implemented Frontend Routes

- `/` — Light-theme RUKO landing page with live backend status summary.
- `/login`, `/register` — HttpOnly cookie sign-in and Elder/Guardian registration.
- `/protect`, `/protect/family`, `/protect/contacts`, `/protect/sessions/:sessionId` — Elder protection home, guardian pairing/approvals, masked trusted contacts, and protection session lifecycle.
- `/guardian`, `/guardian/connect` — Guardian dashboard and pairing code redemption.
- `/settings/profile`, `/settings/privacy`, `/settings/accessibility` — Profile/logout-all, opt-in consent & history, and accessibility preferences.
- `/system` — System diagnostics page displaying live `/api/health` and `/api/capabilities` data.
- `/ui-preview` — Developer component and layout preview route (build-time gated via `VITE_ENABLE_UI_PREVIEW`).
- `*` — Accessible 404 Not Found page.
