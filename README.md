# RUKO — Real-time Voice Defence for Bharat

> **When scams attack through voice, defence should speak back.**

RUKO is a real-time voice-first protection and intervention platform being built to protect elderly Indians and digitally vulnerable individuals from coercive telephone fraud.

---

## Problem

India faces a serious and growing crisis of digital arrest scams, authority impersonation, banking fraud, relative impersonation and coercive telephone manipulation. Scammers exploit fear, urgency, secrecy, isolation and financial pressure. Traditional spam detection systems focus on caller reputation. RUKO aims to go beyond detection by providing active, voice-first intervention.

## Current Status

> **Module 02 — Sessions, Identity & Security**
>
> SQLite + Alembic persistence, Argon2id passphrase authentication (`HttpOnly` cookies + CSRF/Origin protection), two-stage guardian pairing with scoped permissions, HMAC-fingerprinted/masked trusted contacts, opt-in consent ledger, and deterministic protection session lifecycle are implemented. Voice calling, speech recognition, scam detection, automated guardian alerts and AI call takeover remain **not yet implemented**.

| Module | Status |
|--------|--------|
| 00 — Project Foundation | ✅ Implemented |
| 01 — Design System & Application Shell | ✅ Implemented |
| 02 — Sessions, Identity & Security | ✅ Implemented |
| 03–11 — All other modules | 🔲 Pending |

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, TypeScript (strict), Vite, Tailwind CSS |
| Backend | Python 3.11, FastAPI, Pydantic v2, Uvicorn |
| Containerization | Docker, Docker Compose (multi-stage) |
| Testing (backend) | Pytest, HTTPX |
| Testing (frontend) | Vitest, React Testing Library |
| Linting | Ruff (Python), ESLint (TypeScript) |
| CI | GitHub Actions |

---

## Architecture Summary

RUKO uses a **modular monolith** architecture with same-origin production deployment.

- FastAPI serves both the compiled React frontend and the `/api` endpoints.
- React Router handles all client-side navigation.
- The Vite development proxy forwards `/api` requests to the local backend.
- Configuration is centralized in `backend/app/core/config.py` using Pydantic Settings.
- All capabilities are honestly reported through a capability registry.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for details.

---

## Repository Structure

```
ruko/
├── frontend/          React + TypeScript + Vite application
├── backend/           FastAPI + Python backend
├── docs/              Architecture, standards, roadmap and privacy docs
├── scripts/           Utility scripts (size checker, smoke tests)
├── .github/workflows/ GitHub Actions CI
├── Dockerfile         Multi-stage build
├── docker-compose.yml One-command startup
└── .env.example       Environment variable reference
```

---

## Prerequisites

- Docker Desktop 24+ with Compose V2
- Git

For local development:
- Node.js 22+ (`>=22.12.0`, see `.nvmrc`)
- Python 3.11 (canonical runtime used in Docker and CI; host machines with newer Python versions should test final parity in Docker)

---

## One-Command Startup

```bash
docker compose up --build
```

Application URL: **http://localhost:3000**

The application starts without a `.env` file and without API keys.

---

## Local Development

### Backend

```bash
cd backend
python -m venv .venv
# Windows:
.\.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements-dev.txt
python -m uvicorn app.main:app --reload --port 8000
```

Backend URL: http://localhost:8000
API docs: http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm ci
npm run dev
```

Frontend URL: http://localhost:5173

The Vite dev proxy forwards `/api` requests to `localhost:8000`.

---

## Testing

### Backend

```bash
cd backend
python -m pytest -v
python -m ruff check .
python -m ruff format --check .
```

### Frontend

```bash
cd frontend
npm run test
npm run lint
npm run typecheck
npm run build
```

### Source file size check

```bash
python scripts/check_file_sizes.py
```

### Smoke tests (after `docker compose up`)

```bash
python scripts/smoke_test.py http://localhost:3000
```

### Portable browser & accessibility tests

```bash
node scripts/verify_browser.mjs --url http://localhost:3000 --out ./artifacts-screenshots
```

Uses Playwright-managed Chromium when installed, or falls back to a detected system Chrome/Edge/Chromium binary (override via `--browser-path` or `RUKO_BROWSER_EXECUTABLE`).

### Developer UI Preview Route

The `/ui-preview` component demonstration route is enabled by default for local development and hackathon evaluation (`VITE_ENABLE_UI_PREVIEW=true`). For public production builds, disable it at build time (`VITE_ENABLE_UI_PREVIEW=false` or `--build-arg VITE_ENABLE_UI_PREVIEW=false` in Docker). This is a visibility toggle, not a security or authentication boundary.

---

## Environment Configuration

Copy `.env.example` to `.env` for local overrides. The application runs without any `.env` file.

| Variable | Default | Description |
|----------|---------|-------------|
| `RUKO_MODE` | `local` | Runtime mode: local, staging, production |
| `RUKO_PORT` | `3000` | Server port |
| `RUKO_LOG_LEVEL` | `INFO` | Log level |
| `RUKO_LOG_FORMAT` | `json` | Log format: json or text |
| `RUKO_ENABLE_API_DOCS` | `true` | Expose /docs endpoint |

See `.env.example` for the complete reference including future (unimplemented) variables.

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/health` | Backend liveness check |
| `GET` | `/api/capabilities` | Capability registry report |
| `GET` | `/docs` | FastAPI interactive documentation |

### Example: `/api/health`

```json
{
  "status": "healthy",
  "service": "ruko-api",
  "version": "0.1.0",
  "mode": "local",
  "timestamp": "2026-11-27T15:00:00+00:00"
}
```

### Example: `/api/capabilities` (abbreviated)

```json
{
  "version": "0.1.0",
  "mode": "local",
  "capabilities": [
    { "id": "backend_api", "name": "Backend API", "status": "available", "required": true, "reason": null },
    { "id": "speech_to_text", "name": "Multilingual speech recognition", "status": "not_implemented", "required": false, "reason": "Planned for Module 04." }
  ]
}
```

---

## Capability Status

| Status | Meaning |
|--------|---------|
| `available` | Implemented and operational |
| `not_implemented` | Planned for a future module |
| `not_configured` | Installed but missing required credentials |
| `unavailable` | Present but non-functional |
| `degraded` | Partially operational |

---

## Current Limitations

- Voice calling, WebRTC and audio processing are not implemented (Module 03–04).
- Scam detection and coercion analysis are not implemented (Module 05).
- Voice intervention is not implemented (Module 06).
- Guardian alerts are not implemented (Module 07).
- AI call takeover is not implemented (Module 08).
- Incident reporting is not implemented (Module 09).
- Evaluation laboratory is not implemented (Module 10).
- The application operates in a controlled browser environment only. It cannot intercept native cellular calls.
- No user authentication exists in this module.
- No persistent database exists in this module.

---

## Development Roadmap

| Module | Name | Status |
|--------|------|--------|
| 00 | Project Foundation | ✅ |
| 01 | Design System & Application Shell | 🔲 |
| 02 | Sessions, Identity & Security | 🔲 |
| 03 | Ruko Screen & Communication | 🔲 |
| 04 | Ruko Voice | 🔲 |
| 05 | Ruko Sense | 🔲 |
| 06 | Ruko Interrupt | 🔲 |
| 07 | Ruko Guardian | 🔲 |
| 08 | Ruko Takeover | 🔲 |
| 09 | Ruko Rescue | 🔲 |
| 10 | Ruko Evaluation Lab | 🔲 |
| 11 | Packaging & Submission | 🔲 |

---

## Privacy and Security

- Audio processing requires explicit user authorization.
- No silent monitoring.
- No personal voice cloning in this prototype.
- No automatic police dispatch.
- No sensitive data is logged (audio, transcripts, credentials).
- All fraud assessments are risk estimates — not proof of criminal identity.
- The application runs as a non-root user in Docker.

See [`docs/PRIVACY.md`](docs/PRIVACY.md) and [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md).

---

## Hackathon

- **Competition:** Scaler × Wispr — India Runs on Voice
- **Stage:** Round 2
- **Theme:** Everyday Access
- **Submission:** 29 November 2026
