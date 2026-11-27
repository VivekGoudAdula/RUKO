# RUKO — Build Log

## Module 00 — Project Foundation

**Status:** Implemented (awaiting external review; Docker runtime build/up blocked by inactive Docker Desktop daemon on this host)  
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
- **Same-origin smoke test:** `python scripts/smoke_test.py http://127.0.0.1:3000` against live Uvicorn serving compiled `frontend/dist` — 13 passed, 0 failed.
- **Source file size check:** `python scripts/check_file_sizes.py` — 50 files checked, largest is `backend/app/main.py` (248 lines), 0 violations of the 500-line limit.
- **Docker Compose config:** `docker compose config -q` — passed (exit code 0).

---

## Known Limitations & Deviations

- **Docker daemon unavailable in local environment:** `docker compose build` and `docker compose up -d` could not be executed because the Docker Desktop Linux engine pipe (`//./pipe/dockerDesktopLinuxEngine`) was not running on the host machine. Same-origin serving and smoke tests were verified directly via Uvicorn serving the compiled `frontend/dist` on port 3000 instead.
- **License:** No `LICENSE` file was created yet pending repository owner license selection.
- **Local Python version:** Host virtual environment uses Python 3.13.1; `Dockerfile` and CI target Python 3.11.
