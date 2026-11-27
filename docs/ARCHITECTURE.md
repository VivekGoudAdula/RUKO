# RUKO — Architecture Documentation

## Overview

RUKO uses a **modular monolith** architecture. All backend code lives in a single deployable unit organized by domain and responsibility. The frontend is a separate React application that is compiled and served by the same process in production.

This avoids premature microservices complexity while maintaining clean architectural boundaries for future extraction if needed.

---

## Architecture Diagram

```
Browser
  │
  ├── GET /           → React SPA (index.html)
  ├── GET /system     → React SPA (index.html, client-side routing)
  ├── GET /assets/*   → Static assets (JS, CSS, fonts)
  │
  └── GET /api/*      → FastAPI backend
        ├── /api/health
        └── /api/capabilities
```

### Production (Docker)

```
┌─────────────────────────────────────────────┐
│  Docker Container (port 3000)               │
│                                             │
│  ┌─────────────────────────────────────┐    │
│  │  Uvicorn (ASGI server)              │    │
│  │                                     │    │
│  │  ┌─────────────────────────────┐    │    │
│  │  │  FastAPI application        │    │    │
│  │  │                             │    │    │
│  │  │  /api/*  → API routes       │    │    │
│  │  │  /*      → React SPA        │    │    │
│  │  └─────────────────────────────┘    │    │
│  └─────────────────────────────────────┘    │
└─────────────────────────────────────────────┘
```

### Local Development

```
Browser
  ├── :5173 → Vite dev server (React)
  │              └── /api/* proxy → :8000 (FastAPI)
  └── :8000 → FastAPI (direct API access + /docs)
```

---

## Frontend Boundaries

| Directory | Responsibility |
|-----------|---------------|
| `src/app/` | App root, router, providers |
| `src/features/` | Feature modules (one per product domain) |
| `src/components/` | Shared reusable UI components |
| `src/services/` | API client and typed service functions |
| `src/hooks/` | Shared React hooks |
| `src/types/` | Shared TypeScript type contracts |
| `src/config/` | Application constants and configuration |
| `src/styles/` | Global CSS and design tokens |
| `src/test/` | Test setup and shared test utilities |

**Rules:**
- Components must not call `fetch()` directly.
- All API calls go through `services/apiClient.ts`.
- No feature-specific types are shared globally unless truly reusable.
- Configuration values are never hardcoded in component files.

---

## Backend Boundaries

| Directory | Responsibility |
|-----------|---------------|
| `app/main.py` | Application factory and entry point |
| `app/api/` | HTTP routing — thin, delegates to services |
| `app/core/` | Infrastructure: config, logging, exceptions, middleware, lifecycle |
| `app/services/` | Business logic and domain operations |
| `app/schemas/` | Pydantic request/response models |
| `app/utils/` | Stateless utility functions |

**Rules:**
- Routes must remain thin; no business logic in route handlers.
- Services must not import from routes.
- Configuration is loaded from `core/config.py` only.
- No circular imports between modules.
- Type hints are required on all function signatures.

---

## API Communication

- All API endpoints use the `/api` prefix.
- Requests include `X-Request-ID` for correlation.
- Error responses follow a single standardized structure.
- Timestamps are always timezone-aware UTC.
- JSON field names use `snake_case`.

See [`docs/API_CONVENTIONS.md`](API_CONVENTIONS.md).

---

## Same-Origin Production Deployment

The compiled React application is embedded into the Docker image. FastAPI serves it via `StaticFiles` and an SPA catch-all route. This eliminates cross-origin configuration complexity and simplifies deployment.

API routes are matched before the SPA fallback, so `/api/*` always returns JSON — never HTML.

---

## Configuration Management

Configuration is centralized in `app/core/config.py` using Pydantic Settings. Settings are loaded from environment variables with safe defaults. A missing `.env` file is never an error.

No secrets are ever serialized into API responses or logs.

---

## Capability Registry

The capability registry (`app/services/capability_service.py`) is the authoritative source of truth for which RUKO features are implemented.

A capability is marked `available` only when it is genuinely implemented and operational. The presence of an API key environment variable is never sufficient. This prevents dishonest reporting of unimplemented features.

---

## Error Handling

All errors follow a single JSON envelope:

```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Resource not found.",
    "details": [],
    "request_id": "abc-123"
  }
}
```

Stack traces are never returned in production responses.

---

## Logging

Structured JSON logging is used in production. Human-readable text logging is used in development (`RUKO_LOG_FORMAT=text`).

Each log entry contains: timestamp, level, service, event, logger, and contextual extra fields.

Sensitive data (credentials, tokens, transcripts, audio) is never logged.

---

## Testing Strategy

- Backend: Pytest with FastAPI TestClient. Tests run without network, secrets or databases.
- Frontend: Vitest + React Testing Library. API calls are mocked at the service boundary.
- Integration: Smoke tests via `scripts/smoke_test.py` after Docker startup.
- Quality: Ruff (Python), ESLint (TypeScript), source file size checker.

---

## Future Module Integration

Each future module will:
1. Add its capability ID to the capability registry with `not_implemented` status.
2. Implement its backend service under `app/services/`.
3. Add its routes to `app/api/routes/`.
4. Add its frontend feature under `src/features/`.
5. Update the capability status to `available` only when genuinely operational.
6. Add tests before marking the module complete.

Planned capabilities requiring additional infrastructure:
- **WebRTC** (Module 03): WebSocket signaling server, TURN server configuration.
- **Audio processing** (Module 04): AudioWorklet, Faster-Whisper, Silero VAD.
- **ML analysis** (Module 05): Sentence transformers, local classifier.
- **TTS intervention** (Module 06): Speech synthesis, audio injection.
- **Guardian** (Module 07): Real-time push notifications, Firebase or WebSocket alerts.
- **Database** (Module 02): SQLAlchemy + SQLite for session and user persistence.
