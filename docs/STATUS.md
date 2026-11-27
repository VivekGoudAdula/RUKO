# RUKO — Project Status

**Current Version:** `0.1.0`  
**Active Module:** Module 00 — Project Foundation  
**Overall Readiness:** Foundation implemented and verified in Docker Compose (`http://localhost:3000`); ready for external technical review.

---

## Module Status Summary

| Module | Name | Status | Notes |
|---|---|---|---|
| 00 | Project Foundation | Implemented | All backend, frontend, config, logging, error, test, Docker, CI, and doc deliverables complete and verified (`20/20` smoke tests, `31/31` backend tests, `23/23` frontend tests). |
| 01 | Design System & Application Shell | Pending | — |
| 02 | Sessions, Identity & Security | Pending | — |
| 03 | Ruko Screen & Communication | Pending | — |
| 04 | Ruko Voice | Pending | — |
| 05 | Ruko Sense | Pending | — |
| 06 | Ruko Interrupt | Pending | — |
| 07 | Ruko Guardian | Pending | — |
| 08 | Ruko Takeover | Pending | — |
| 09 | Ruko Rescue | Pending | — |
| 10 | Ruko Evaluation Lab | Pending | — |
| 11 | Production Packaging & Submission | Pending | — |

---

## Implemented Endpoints

- `GET /api/health` — Returns service liveness, version, mode, and UTC timestamp.
- `GET /api/capabilities` — Returns the 11-entry capability registry (`backend_api` = `available`; all 10 future capabilities = `not_implemented`).
- `GET /docs`, `GET /openapi.json` — FastAPI interactive API documentation (when `RUKO_ENABLE_API_DOCS=true`).

## Implemented Frontend Routes

- `/` — Minimal light-theme RUKO foundation landing screen with live backend connectivity indicator.
- `/system` — System diagnostics page displaying live `/api/health` and `/api/capabilities` data.
- `*` — Accessible 404 Not Found page.
