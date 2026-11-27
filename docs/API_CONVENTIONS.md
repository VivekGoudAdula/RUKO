# RUKO — API Conventions

## Overview

This document defines the stable API conventions for RUKO.
All backend routes and frontend API client code must follow these conventions.

---

## URL Structure

- All API routes use the `/api` prefix.
- Routes use lowercase, hyphen-separated resource names.
- Route parameters use `snake_case` or path segments (e.g., `/api/sessions/{session_id}`).

## HTTP Methods

| Method | Use |
|--------|-----|
| `GET` | Read resource or list resources |
| `POST` | Create resource or trigger action |
| `PUT` | Replace resource |
| `PATCH` | Partial update |
| `DELETE` | Remove resource |

## Response Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created |
| 204 | No content (delete) |
| 400 | Bad request |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not found |
| 422 | Validation error |
| 500 | Internal server error |
| 503 | Service unavailable |

---

## Success Responses

Success responses return the documented typed resource directly. No unnecessary wrapper envelopes.

Example:
```json
{
  "status": "healthy",
  "service": "ruko-api",
  "version": "0.1.0",
  "mode": "local",
  "timestamp": "2026-11-27T15:00:00Z"
}
```

---

## Error Responses

All error responses use a single standardized envelope:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "The submitted request is invalid.",
    "details": ["field_name: error description"],
    "request_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
  }
}
```

### Error Codes

| Code | HTTP Status | Meaning |
|------|-------------|---------|
| `VALIDATION_ERROR` | 422 | Invalid request data |
| `NOT_FOUND` | 404 | Resource not found |
| `BAD_REQUEST` | 400 | Malformed request |
| `UNAUTHORIZED` | 401 | Authentication required |
| `FORBIDDEN` | 403 | Insufficient permissions |
| `CAPABILITY_UNAVAILABLE` | 503 | Feature not available |
| `INTERNAL_ERROR` | 500 | Unexpected server error |

Stack traces are never included in error responses.

---

## Request Correlation

Every request and response carries a `X-Request-ID` header:

- If a valid UUID is provided in the request, it is echoed back.
- If the header is absent or malformed, a new UUID is generated.
- The request ID is included in error response bodies.
- The request ID appears in structured log entries.

Validation: The incoming `X-Request-ID` must match `[a-f0-9\-]{8,36}` (case-insensitive). Malformed values are replaced silently.

---

## Timestamps

- All timestamps are timezone-aware UTC.
- Serialization: ISO 8601 with `Z` suffix or `+00:00` offset.
- Example: `"2026-11-27T15:00:00Z"`
- Naive datetime values are never used for cross-system events.
- The frontend formats timestamps for the user's local timezone.

---

## Naming Conventions

| Context | Convention |
|---------|-----------|
| JSON field names | `snake_case` |
| Python identifiers | `snake_case` (PEP 8) |
| TypeScript variables | `camelCase` |
| TypeScript types/interfaces | `PascalCase` |
| URL paths | `kebab-case` |
| Capability IDs | `snake_case`, stable (never renamed) |
| Error codes | `SCREAMING_SNAKE_CASE`, stable |

---

## Schema Consistency

Frontend TypeScript types in `src/types/api.ts` must remain consistent with backend Pydantic schemas in `backend/app/schemas/`.

When a backend schema changes, the corresponding frontend type must be updated in the same commit.

---

## Documentation

FastAPI interactive documentation is available at `/docs` when `RUKO_ENABLE_API_DOCS=true`.
The OpenAPI schema is available at `/openapi.json`.

Both are disabled in production by setting `RUKO_ENABLE_API_DOCS=false`.
