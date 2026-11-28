# RUKO — Project Status

**Current Version:** `0.1.0`  
**Active Module:** Module 01 — Design System & Application Shell  
**Overall Readiness:** Module 01 implemented and verified in Docker Compose (`http://localhost:3000`); ready for external technical review.

---

## Module Status Summary

| Module | Name | Status | Notes |
|---|---|---|---|
| 00 | Project Foundation | Implemented | Approved baseline (`fa2c88f`). |
| 01 | Design System & Application Shell | Implemented | Light-theme design tokens, self-hosted fonts, `ruko.` SVG branding, reusable UI/safety/elder primitives, 3 layouts, 5-locale i18n, `/settings/accessibility`, `/ui-preview` (build-time gated via `VITE_ENABLE_UI_PREVIEW`), Node 22 alignment, 38/38 frontend tests, 0 Axe violations, 24/24 local same-origin smoke tests. |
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

- `/` — Redesigned light-theme RUKO landing page with live backend status summary.
- `/system` — System diagnostics page displaying live `/api/health` and `/api/capabilities` data.
- `/settings/accessibility` — Local accessibility preferences (text size, enhanced light contrast, reduced motion, larger touch controls).
- `/ui-preview` — Developer component and layout preview route (clearly labelled as sample states).
- `*` — Accessible 404 Not Found page.
