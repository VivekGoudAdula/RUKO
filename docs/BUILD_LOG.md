# RUKO — Build Log

## Module 01 — Stabilization & Acceptance Verification

**Status:** Verified locally and via headless Chrome/Axe; Docker build/runtime with `node:22-alpine` pending Docker Desktop engine startup on host  
**Version:** `0.1.0`

### Corrections Applied
- **Node.js 22 alignment:** Standardized frontend build runtime on Node.js 22 (`node:22-alpine` in `Dockerfile`, `"22"` in `.github/workflows/ci.yml`, `"engines": { "node": ">=22.12.0" }` in `frontend/package.json`, `.nvmrc` = `22`) to satisfy `i18next@27.2.10` (`>=22`), `react-i18next@18.0.3` (`>=22`), and `@axe-core/playwright@4.14.1` (`>=22.12.0`).
- **Developer preview build-time gating:** Added `ARG VITE_ENABLE_UI_PREVIEW=true` / `ENV VITE_ENABLE_UI_PREVIEW` in `Dockerfile`, documented in `.env.example` and `README.md`, and added unit test coverage verifying `/ui-preview` is omitted from navigation when `VITE_ENABLE_UI_PREVIEW=false`.
- **Portable browser verification (`scripts/verify_browser.mjs`):** Removed hardcoded developer paths; supports Playwright-managed Chromium, `--browser-path` / `RUKO_BROWSER_EXECUTABLE`, `--url` / `RUKO_BASE_URL`, `--out` / `RUKO_SCREENSHOT_DIR`, cross-platform fallback detection, and `.gitignore` exclusions for `artifacts-screenshots/`.
- **Dependency audits:**
  - `npm audit --omit=dev`: `2 moderate` (`react-router` / `react-router-dom` `6.0.0 - 7.17.0`, fix requires breaking major upgrade to v7). Zero newly introduced runtime vulnerabilities.
  - `npm audit`: `8 vulnerabilities (5 moderate, 1 high, 2 critical)` — same 2 runtime + 6 dev-only (`vitest` / `tinypool` / `esbuild` / `vite` / `@vitest/mocker`) as Module 00.
  - Isolated Python audit (`uvx pip-audit --no-deps -r backend/requirements.txt`): `14` known vulnerabilities in `starlette==0.41.3` (transitive from `fastapi==0.115.6`, fixed in `0.47.2`–`1.3.1`). Scheduled for remediation before public deployment.
- **Verification:** 38/38 frontend tests, ESLint (0 warnings), TypeScript strict (0 errors), production build, 31/31 backend tests, Ruff lint/format, 115 handwritten source files <= 500 lines (max 272 lines), 24/24 local same-origin smoke tests, and 0 Axe WCAG 2.2 AA violations across 5 views / 7 responsive widths.
- **Docker limitation in this pass:** `docker compose config -q` passed (exit 0), but `docker compose up -d --build` could not run because the Docker Desktop Linux engine pipe (`//./pipe/dockerDesktopLinuxEngine`) was inactive on the host after restart.

---

## Module 01 — Design System & Application Shell

**Status:** Implemented and Docker/Browser-verified (awaiting external review)  
**Version:** `0.1.0`

### Summary
- Implemented centralized light-theme design tokens (`tokens.css`, `typography.css`, `accessibility.css`, `animations.css`), self-hosted Fontsource fonts (`Manrope`, `Inter`, `Noto Sans Devanagari/Telugu/Tamil/Bengali`), and original `ruko.` SVG brand assets (`RukoSymbol`, `RukoLogo`, `favicon.svg`).
- Built reusable UI primitives (`ui/`), feedback states (`feedback/`), safety presentation primitives (`safety/`), elder accessibility primitives (`accessibility/`), responsive navigation (`Header`, `Footer`, `MobileMenu`, `LanguageSelector`, `SkipLink`, `GuardianSidebar`), and 3 layout shells (`PublicLayout`, `ElderLayout`, `GuardianLayout`).
- Implemented `AccessibilityProvider` and `/settings/accessibility` (text size, enhanced light contrast, reduced motion, larger touch controls, localStorage persistence, reset).
- Implemented 5-locale `i18next` localization (`en-IN`, `hi-IN`, `te-IN`, `ta-IN`, `bn-IN`) with 5 namespaces per locale.
- Redesigned `/` (`LandingPage`), refactored `/system` (`SystemPage`) and `NotFoundPage`, and added `/ui-preview` (`UIPreviewPage`).
- Fixed 5 Axe contrast findings (swatch hex opacity and `ElderActionButton` supporting text opacity).
- Verified: 37/37 frontend tests, ESLint (0 warnings), TypeScript strict (`0` errors), production Vite build, 31/31 backend tests, Ruff lint/format, 115 handwritten source files <= 500 lines (max 272 lines), 24/24 Docker smoke tests on `http://localhost:3000`, and 0 Axe WCAG 2.2 AA violations across all 5 scanned views.

---

## Module 00 — Project Foundation

**Status:** Implemented and Docker-verified (awaiting external review)  
**Version:** `0.1.0`

---

## Architecture Decisions

1. **Modular Monolith:** Single deployable unit (`backend/app` + compiled `frontend/dist`) organized by domain and responsibility (`api/`, `core/`, `schemas/`, `services/`, `utils/` on backend; `app/`, `components/`, `config/`, `features/`, `hooks/`, `services/`, `styles/`, `types/` on frontend).
2. **Same-Origin Production Deployment:** FastAPI serves the compiled React SPA from `static/dist` with an explicit `/api/*` exclusion in the SPA catch-all so unknown API routes return structured JSON 404 errors rather than HTML.
3. **Vite Dev Proxy:** Local frontend development (`:5173`) proxies `/api` to FastAPI (`:8000`) with no hardcoded backend URLs in frontend source code.
4. **Honest Capability Registry:** `app/services/capability_service.py` marks only `backend_api` as `available`; all 10 future module capabilities remain `not_implemented` regardless of environment variables.
5. **Light-Theme Exclusivity:** Global CSS tokens and Tailwind configuration enforce light theme only (`color-scheme: light`).
6. **Zero-Credential Startup:** Pydantic Settings (`app/core/config.py`) provides safe defaults for all fields; missing `.env` or missing AI/telecom keys never block startup.

---

## Dependencies Introduced

### Backend (`backend/requirements.txt` & `backend/requirements-dev.txt`)
- `fastapi==0.115.6` — ASGI web framework and OpenAPI schema generation.
- `uvicorn[standard]==0.32.1` — ASGI server for local dev and container runtime.
- `pydantic==2.10.3` — Typed request/response validation.
- `pydantic-settings==2.6.1` — Centralized environment configuration.
- `httpx==0.28.1` — HTTP client required by FastAPI `TestClient`.
- `pytest==8.3.4`, `pytest-asyncio==0.24.0` — Offline backend test suite.
- `ruff==0.8.4` — Python linting and formatting.

### Frontend (`frontend/package.json`)
- `react@^18.3.1`, `react-dom@^18.3.1` — UI rendering.
- `react-router-dom@^6.28.1` — Client-side routing (`/`, `/system`, `*`).
- `lucide-react@^0.469.0` — Accessible vector icons.
- `typescript@^5.7.2`, `vite@^6.0.6`, `tailwindcss@^3.4.17`, `postcss@^8.4.49`, `autoprefixer@^10.4.20` — Build, strict type checking, and styling.
- `vitest@^2.1.8`, `@testing-library/react@^16.1.0`, `@testing-library/jest-dom@^6.6.3`, `@testing-library/user-event@^14.5.2`, `jsdom@^25.0.1` — Frontend unit and behaviour tests.
- `eslint@^9.17.0`, `typescript-eslint@^8.18.1`, `@typescript-eslint/eslint-plugin@^8.18.1`, `@typescript-eslint/parser@^8.18.1`, `eslint-plugin-react-hooks@^5.1.0`, `eslint-plugin-react-refresh@^0.4.16`, `globals` — Strict TypeScript/React linting.

---

## Verification Performed

- **Backend tests:** `python -m pytest -v` — 31 passed, 0 failed.
- **Backend lint & format:** `ruff check .` and `ruff format --check .` — passed (0 errors, 22 files formatted).
- **Frontend lint:** `npm run lint` — passed (0 errors, 0 warnings).
- **Frontend typecheck:** `npm run typecheck` — passed (0 errors).
- **Frontend tests:** `npm run test` — 4 test files, 23 tests passed, 0 failed.
- **Frontend production build:** `npm run build` — passed.
- **Docker Compose config & build:** `docker compose config -q` (exit 0) and `docker compose build` (exit 0, image `app-ruko:latest`, `278MB`).
- **Docker container runtime (no `.env`, no API keys):** `docker compose up -d` reached `healthy` status on port `3000`; `python --version` = `Python 3.11.18`; `id` = `uid=1001(rukouser) gid=1001(ruko)` (non-root).
- **Docker smoke tests:** `python scripts/smoke_test.py http://localhost:3000` — 20 passed, 0 failed before restart, and 20 passed, 0 failed after `docker compose restart`.
- **Source file size check:** `python scripts/check_file_sizes.py` — 50 files checked, largest is `backend/app/main.py` (272 lines), 0 violations of the 500-line limit.
- **Frontend dependency audit (`npm audit`):**
  - Production (`npm audit --omit=dev`): 2 moderate advisories (`react-router` / `react-router-dom` `6.0.0 - 7.17.0`, fix requires breaking major upgrade to `react-router-dom@7.18.7`).
  - All dependencies (`npm audit`): 8 vulnerabilities (5 moderate, 1 high, 2 critical) across `react-router-dom` (runtime) and dev-only tooling (`vitest`, `vite`, `esbuild`, `tinypool`, `@vitest/mocker`). No `npm audit fix --force` was run.
- **Python dependency audit:** `pip_audit` is not installed in the local `.venv`, so automated Python CVE scanning was not executed.

---

## Corrections Applied During Acceptance Pass

- **`backend/app/main.py`:** Fixed `handle_404` and `handle_http_exception` returning `PlainTextResponse` instead of re-raising `HTTPException` (which caused Starlette to emit HTTP 500 on non-`/api` 404s), and added missing-static-asset 404 handling in `spa_fallback` so `/assets/*` and static file extensions return HTTP 404 rather than `index.html`.
- **`scripts/smoke_test.py`:** Expanded from 13 to 20 checks covering `X-Request-ID` generation and propagation, standardized JSON 404 error structure with `request_id`, missing static assets returning 404, and `/docs` + `/openapi.json` availability.

---

## Known Limitations & Deviations

- **License:** No `LICENSE` file was created yet pending repository owner license selection.
- **Local Python version:** Host `.venv` uses Python 3.13.1 (Python 3.11 is not installed locally on the Windows host); canonical Python 3.11 (`Python 3.11.18`) is verified inside the Docker container and targeted in CI.
- **Remote CI:** GitHub Actions workflow `.github/workflows/ci.yml` has not been executed remotely yet.
