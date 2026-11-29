# RUKO — Submission & Demo Guide

**Project:** RUKO — Real-time Voice Defence for Bharat  
**Tagline:** *When scams attack through voice, defence should speak back.*  
**Hackathon:** Scaler × Wispr — India Runs on Voice (`Everyday Access`)  
**Active Release:** Round 2 (RUKO Core: Listen, Understand, Warn, Report)  
**Future Release:** Round 3 (RUKO Advanced: Connect, Intervene, Disengage — Gated & Preserved)

---

## 1. Product Strategy: Round 2 Core & Round 3 Advanced

During product exploration, RUKO was simplified to ensure an intuitive, accessible experience for elderly users while strictly preserving all advanced engineering capabilities:

- **Round 2 (Active by Default, `RUKO_PRODUCT_PHASE=2`) — RUKO Core:**
  - *Listen. Understand. Warn. Report.*
  - Immediate, friction-free onboarding focused on the protected user (no family pairing required to start).
  - Mode A (WebRTC call screening & protection) and Mode B (standalone second-device speakerphone monitoring).
  - Local multilingual speech recognition (Faster-Whisper CPU) + Silero VAD.
  - Real-time explainable coercion detection (12 behavioural signals, 0–100 risk score).
  - Spoken safety warnings directed locally to the elder.
  - Incident report drafting, evidence redaction, and PDF/text export with 1930 cybercrime helpline guidance.
  - Evaluation Lab (`/evaluation`) & System Diagnostics (`/system`).

- **Round 3 (Reserved & Gated, `RUKO_PRODUCT_PHASE=3`) — RUKO Advanced:**
  - *Connect. Intervene. Disengage.*
  - Two-stage guardian pairing & granular permissions.
  - Live guardian console, real-time WebSocket safety alerts, and remote safety checks.
  - Explicitly authorized AI voice takeover (WebRTC track replacement, 9 dialogue intents, bounded disengagement).
  - *All backend engines, database tables, migrations, and frontend components remain 100% implemented and can be unlocked instantly with `RUKO_PRODUCT_PHASE=3`.*

---

## 2. Three-Minute YouTube Demo Script (Target: 2:50)

- **YouTube Title:** `RUKO — Real-time Voice Defence for Bharat | Scaler × Wispr India Runs on Voice`
- **YouTube Description:**
  `RUKO protects elderly Indians from coercive voice scams ("digital arrest", OTP/bank impersonation, remote-access fraud) with real-time multilingual speech recognition, explainable coercion intelligence, spoken warnings, live family guardian alerts, explicitly authorized AI call takeover, and privacy-redacted incident reporting. Built with a clean Round 2 elder protection core and a preserved Round 3 family-shield architecture.`

### Setup Before Recording
1. Start RUKO locally (`docker compose up --build` or dev servers) at `http://localhost:3000`.
2. Open clean browser profiles/windows:
   - **Primary Demo (Round 2 Core):**
     - **Caller** (`/caller`)
     - **Elder** (`/protect` and `/protect/listen`)
   - **Advanced Capabilities (Round 3 Gated Preview):**
     - Switch `RUKO_PRODUCT_PHASE=3` to showcase Guardian Console (`/guardian`) and Authorized Takeover on `/call/:callId`.
3. Use controlled actors and synthetic data only (never real credentials or PII).

### Shot List & Narration (`0:00 – 2:50`)

| Time | Screen / Visual | Spoken Narration |
|---|---|---|
| **0:00–0:20** | `/` Landing page + `/system` | "Every day, elderly Indians lose life savings to coercive voice scams—from fake 'digital arrest' to banking OTP intimidation. Traditional caller ID only warns before you pick up. RUKO stays on the call and defends the user in real time." |
| **0:20–0:40** | **Elder Registration & Protection Home** (`/protect`) | "In Round 2, we simplified RUKO to its core: Listen, Understand, Warn, and Report. An elder user registers in seconds and starts protection immediately—no complicated family setup required." |
| **0:40–1:10** | **Speakerphone Mode** (`/protect/listen`) or **WebRTC Call** (`/call/:callId`) | "RUKO operates either directly during WebRTC calls or on a second phone next to a speakerphone. As the caller threatens digital arrest and demands money, Faster-Whisper transcribes speech locally, and Ruko Sense detects coercive pressure across 12 behavioural patterns." |
| **1:10–1:35** | **Live Warnings & Risk Escalation** | "The moment risk escalates, RUKO speaks a calm, clear safety warning directly to the elder, advising them to pause, hang up, and verify with trusted contacts." |
| **1:35–2:05** | **Incident Report & Export** (`/protect/incidents/:id/report`) | "After the call, Ruko Rescue prepares a structured cybercrime complaint draft with all sensitive numbers and OTPs automatically redacted, ready for one-click PDF export with national 1930 cybercrime helpline guidance." |
| **2:05–2:25** | **Evaluation Lab** (`/evaluation`) | "In our reproducible evaluation benchmark across 200 frozen multilingual scenarios, Ruko Sense achieves 91.11% recall and 81.19% F1—more than double keyword-only baselines—with zero high-risk false positives on genuine conversations." |
| **2:25–2:45** | **Round 3 Preview & Architecture** | "All advanced family-collaboration features—including live guardian alerts and authorized AI call takeover—are already fully engineered and reserved for Round 3, unlockable with a single feature flag." |
| **2:45–2:50** | **Closing** | "RUKO runs locally with one Docker command, zero mandatory API keys, and complete privacy. When scams attack through voice, defence should speak back." |

---

## 3. Submission Summary

| Dimension | Details |
|---|---|
| **Problem Solved** | Coercive voice scams targeting vulnerable elderly citizens in India (digital arrest, bank impersonation, remote control fraud). |
| **Active Release** | **Round 2 (RUKO Core)**: Zero-friction onboarding, WebRTC calling, second-device speakerphone monitoring, local multilingual STT + VAD, explainable coercion detection, spoken local warnings, incident PDF generation. |
| **Roadmap / Gated** | **Round 3 (RUKO Advanced)**: Guardian dashboard, real-time family alerts, safety checks, WebRTC outgoing audio replacement & bounded AI call takeover. Preserved and switchable via `RUKO_PRODUCT_PHASE=3`. |
| **Deployment** | Self-contained, local-first Docker deployment (`docker compose up --build`). No mandatory third-party cloud API keys required. |
| **Verification** | 100% passing backend tests (`pytest`), passing frontend unit tests (`vitest`), full TypeScript validation, and frozen 200-scenario multilingual evaluation dataset. |
