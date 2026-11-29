# RUKO — Submission & 3-Minute Demo Script

**Project:** RUKO — Real-time Voice Defence for Bharat  
**Tagline:** *When scams attack through voice, defence should speak back.*  
**Hackathon:** Scaler × Wispr — India Runs on Voice (`Everyday Access`)

---

## 1. Three-Minute YouTube Demo Script (Target: 2:50)

- **YouTube Title:** `RUKO — Real-time Voice Defence for Bharat | Scaler × Wispr India Runs on Voice`
- **YouTube Description:**
  `RUKO protects elderly Indians from coercive voice scams ("digital arrest", OTP/bank impersonation, remote-access fraud) with real-time multilingual speech recognition, explainable coercion intelligence, spoken warnings, live family guardian alerts, explicitly authorized AI call takeover, and privacy-redacted incident reporting. Runs locally via one-command Docker without mandatory API keys.`

### Setup Before Recording
1. Start RUKO locally (`docker compose up --build` or local dev servers) at `http://localhost:3000`.
2. Open 3 clean browser profiles/windows:
   - **Caller** (`caller_demo`): `/caller`
   - **Elder** (`elder_demo`, monitoring consent enabled in `/settings/privacy`): `/protect`
   - **Guardian** (`guardian_demo`, paired with `elder_demo`): `/guardian`
3. Use controlled actors and synthetic data only (never real passwords, OTPs, or phone numbers).

### Shot List & Narration (`0:00 – 2:50`)

| Time | Screen / Visual | Spoken Narration |
|---|---|---|
| **0:00–0:15** | `/` Landing page (`ruko.`) + `/system` | "Every day, elderly Indians lose life savings to voice scams like fake 'digital arrest' and bank OTP coercion. Caller ID only warns before you pick up—RUKO stays on the call and defends you in real time." |
| **0:15–0:35** | **Caller** (`/caller`) dials `elder_demo`; **Elder** accepts with RUKO protection on `/call/:callId` | "Here, a caller reaches our elder user. RUKO screens trusted contacts locally, and once the elder accepts with protection enabled, real-time WebRTC audio monitoring begins." |
| **0:35–1:05** | **Elder** `/call/:callId` live transcript + `LiveRiskPanel` climbing | "As the caller pressures the elder—'CBI cyber branch, digital arrest warrant, transfer money now, tell me your OTP'—Faster-Whisper transcribes speech locally, and Ruko Sense flags coercive signals across 12 behavioural categories in milliseconds." |
| **1:05–1:25** | **Elder** `/call/:callId` `InterventionPanel` playing warning | "When risk escalates, Ruko Interrupt ducks the caller's audio and speaks a clear warning directly to the elder—telling them to stop and verify with family before acting." |
| **1:25–1:45** | **Guardian** `/guardian` receiving live alert + clicking Acknowledge / Safety Check | "At the same time, the paired family guardian receives a live WebSocket alert with explainable risk reasons—no raw audio exposed—and can immediately acknowledge or trigger a safety check." |
| **1:45–2:05** | **Elder** clicks **Authorize Takeover** → **Caller** hears RUKO refusal + call ends | "If the elder feels overwhelmed, they can explicitly authorize Ruko Takeover. RUKO replaces the outgoing WebRTC voice track, states that an AI safety assistant is speaking, refuses financial or OTP requests, and safely ends the call." |
| **2:05–2:25** | **Elder** `/protect/incidents/:id/report` + PDF / UTF-8 export | "Afterwards, Ruko Rescue compiles a privacy-redacted incident draft—masking any spoken OTPs or PINs—ready for PDF or UTF-8 export with India's 1930 cybercrime helpline guidance." |
| **2:25–2:40** | `/evaluation` Evaluation Lab dashboard | "Across 200 frozen multilingual scenarios, Ruko Sense achieves 91.11% recall and 81.19% F1—more than double our keyword-only baseline—with zero high-risk false positives on genuine conversations." |
| **2:40–2:50** | `/` Landing page + `docker compose up --build` terminal | "RUKO runs locally with one Docker command, zero mandatory API keys, and opt-in consent. When scams attack through voice, defence should speak back." |

### Recording Checklist
- [ ] Three authenticated contexts ready (`caller_demo`, `elder_demo`, `guardian_demo`).
- [ ] Microphone permissions granted; no real PII/OTPs/passwords visible.
- [ ] Total runtime `<= 3:00` (target `2:50`).
- [ ] Video uploaded as Public or Unlisted on YouTube.

---

## 2. Final Submission Checklist

| Requirement | Status | Notes |
|---|---|---|
| Working prototype (Modules 00–10) | **Verified** | Full backend (`pytest`) and frontend (`typecheck`, `lint`, `vitest`) suites pass. |
| Sufficient original handwritten implementation | **Verified** | `331` source files checked (`check_file_sizes.py`). |
| Root-level `docker-compose.yml` & one-command startup | **Verified / Building** | `docker compose up --build` on `http://localhost:3000` with no `.env` or API keys. |
| Audio asset licensing | **Verified (en-IN)** | 85 Edge TTS files removed; 19 `en-IN` MP3s generated via `System.Speech` + `ffmpeg` (`PROVENANCE.md`); regional warnings use `speechSynthesis` fallback. |
| Text-readable pitch deck PDF (< 10 MB) | **Skipped by user** | User explicitly opted out of pitch deck generation in favor of the 3-minute demo script. |
| Live 3-context browser WebRTC E2E | **Pending user action** | Requires manual 3-window browser walkthrough with live microphone input. |
| Public GitHub repository & YouTube demo (`<= 3:00`) | **Pending user action** | User to review, commit/push, record, and submit URLs. |
