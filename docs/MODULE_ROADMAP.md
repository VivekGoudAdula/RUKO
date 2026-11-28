# RUKO — Module Roadmap

## Status Legend

| Symbol | Meaning |
|--------|---------|
| ✅ | Implemented and verified |
| 🔲 | Pending |
| 🚧 | In progress |
| ⛔ | Blocked |

---

## Module 00 — Project Foundation

**Status:** ✅ Implemented

**Objective:** Create a clean, production-minded, modular full-stack application foundation.

**Scope:**
- Repository structure and Git initialization.
- React + TypeScript + Vite frontend foundation.
- FastAPI + Python backend foundation.
- Docker multi-stage build and Docker Compose.
- Centralized configuration using Pydantic Settings.
- Shared API contracts (health and capabilities endpoints).
- Structured logging.
- Standardized error handling.
- Request correlation middleware.
- Frontend and backend testing infrastructure.
- Source file size checker.
- Smoke test script.
- GitHub Actions CI foundation.
- Project documentation.

**Acceptance gate:** Frontend and backend start through Docker without credentials.

---

## Module 01 — Design System & Application Shell

**Status:** ✅ Implemented

**Objective:** Complete light-theme visual foundation with accessible, reusable components.

**Dependencies:** Module 00.

**Scope:**
- Design tokens, typography and colour system (`tokens.css`, `typography.css`, `accessibility.css`, self-hosted Fontsource fonts).
- Original `ruko.` SVG branding (`RukoSymbol`, `RukoLogo`, `favicon.svg`).
- Reusable UI component library (`ui/`, `feedback/`, `safety/`, `accessibility/`).
- Responsive navigation and application layouts (`PublicLayout`, `ElderLayout`, `GuardianLayout`, `Header`, `Footer`, `MobileMenu`, `GuardianSidebar`).
- Accessibility preferences (`AccessibilityProvider`, `/settings/accessibility`) and developer component preview (`/ui-preview`).
- 5-language localization infrastructure (`en-IN`, `hi-IN`, `te-IN`, `ta-IN`, `bn-IN`).

**Acceptance gate:** Responsive, accessible application shell with consistent light-theme design.

---

## Module 02 — Sessions, Identity & Security

**Status:** ✅ Implemented

**Objective:** Shared infrastructure for all protection workflows.

**Dependencies:** Modules 00–01.

**Scope:**
- Elder and guardian identity models.
- Secure session management.
- Guardian pairing and permissions.
- Trusted-contact registry.
- Consent management and data lifecycle.
- SQLite models and migrations via SQLAlchemy.

**Acceptance gate:** Authorized users can create, join and manage isolated protection sessions.

---

## Module 03 — Ruko Screen & Communication

**Status:** 🔲 Pending

**Objective:** Incoming calls and actual browser-to-browser communication.

**Dependencies:** Modules 00–02.

**Scope:**
- WebSocket connection manager.
- WebRTC signaling server.
- Peer-to-peer audio calling.
- Incoming-call interface and contact screening.
- Protection activation, call controls and disconnect handling.

**Acceptance gate:** Two clients can establish a real audio call and independently control protection.

---

## Module 04 — Ruko Voice

**Status:** 🔲 Pending

**Objective:** Multilingual audio-processing pipeline.

**Dependencies:** Modules 00–03.

**Scope:**
- AudioWorklet capture and resampling.
- Audio streaming and buffering.
- Voice activity detection (Silero VAD).
- Faster-Whisper transcription.
- Language selection and mixed-language processing.
- Transcript streaming and voice failure handling.

**Acceptance gate:** Actual spoken audio produces timestamped transcript segments with measured latency.

---

## Module 05 — Ruko Sense

**Status:** 🔲 Pending

**Objective:** Original coercion intelligence engine.

**Dependencies:** Modules 00–04.

**Scope:**
- Multilingual text normalization.
- Behavioural signal extraction.
- Semantic similarity and contextual analysis.
- Local classifier and training pipeline.
- Temporal risk memory.
- Evidence-based scoring and uncertainty handling.
- Detection API and risk event streaming.

**Acceptance gate:** Unseen scam and genuine examples produce explainable, testable risk decisions.

---

## Module 06 — Ruko Interrupt

**Status:** 🔲 Pending

**Objective:** Active voice intervention and safety policies.

**Dependencies:** Modules 00–05.

**Scope:**
- Deterministic risk state machine.
- Intervention policy engine.
- Localized warning messages.
- Speech synthesis and bundled audio.
- Alert deduplication and protection controls.

**Acceptance gate:** Real detection events automatically trigger appropriate spoken interventions.

---

## Module 07 — Ruko Guardian

**Status:** 🔲 Pending

**Objective:** Live family intervention and safety confirmation.

**Dependencies:** Modules 00–06.

**Scope:**
- Authenticated real-time alert delivery.
- Guardian dashboard and incident timeline.
- Alert acknowledgement and delivery states.
- Trusted contact escalation.
- Guardian connection and safety confirmation.

**Acceptance gate:** A separate connected device receives and acknowledges genuine risk alerts.

---

## Module 08 — Ruko Takeover

**Status:** 🔲 Pending

**Objective:** Authorized active call handling.

**Dependencies:** Modules 00–07.

**Scope:**
- Voice takeover authorization.
- Outgoing WebRTC audio-track replacement.
- Restricted assistant dialogue engine.
- Caller audio isolation and safe disengagement.
- Takeover cancellation and recovery.

**Acceptance gate:** The disclosed AI assistant can replace the outgoing voice track and safely end a controlled call.

---

## Module 09 — Ruko Rescue

**Status:** 🔲 Pending

**Objective:** Incident preparation and official reporting assistance.

**Dependencies:** Modules 00–08.

**Scope:**
- Incident metadata extraction.
- Evidence review and sensitive-data redaction.
- Structured complaint generation.
- Downloadable PDF and official reporting guidance.

**Acceptance gate:** An authorized user can generate an accurate, reviewable incident report.

---

## Module 10 — Ruko Evaluation Lab

**Status:** 🔲 Pending

**Objective:** Scientific testing and measurable proof.

**Dependencies:** Modules 00–09.

**Scope:**
- Labeled multilingual evaluation dataset.
- Independent holdout and negative examples.
- Transcript-level benchmark runner.
- Audio-to-intervention benchmark.
- Metrics and evaluation dashboard.
- End-to-end, security and failure-mode testing.

**Acceptance gate:** Actual reproducible metrics are available without fabricated results.

---

## Module 11 — Production Packaging & Submission

**Status:** 🔲 Pending

**Objective:** Final integration, deployment and delivery.

**Dependencies:** All previous modules.

**Scope:**
- Clean Docker and no-key acceptance testing.
- Public deployment and cross-device verification.
- GitHub README, documentation and build log finalization.
- Text-readable PDF pitch deck.
- Three-minute YouTube demo and submission verification.

**Acceptance gate:** All mandatory submission requirements have been independently checked.
