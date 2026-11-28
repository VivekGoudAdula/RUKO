#!/usr/bin/env python3
"""
RUKO — Smoke test script.

Verifies that core HTTP endpoints, SPA routing, static assets, request
correlation, API docs, and standardized error responses work correctly.
Intended for use after `docker compose up` or local server startup.

Usage:
    python scripts/smoke_test.py [BASE_URL]

    BASE_URL defaults to http://localhost:3000

Exit code:
    0 — All mandatory checks passed.
    1 — One or more checks failed.
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

DEFAULT_BASE_URL = "http://localhost:3000"
TIMEOUT_SECONDS = 10


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str = ""


def fetch(
    url: str,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, str], dict[str, Any] | str | None]:
    """
    Perform a GET request and return (status_code, lowercased_headers, body).

    Returns body as dict if JSON, str if HTML/text, None on error.
    """
    req_headers = {"Accept": "application/json, text/html"}
    if headers:
        req_headers.update(headers)

    try:
        req = urllib.request.Request(url, headers=req_headers)
        with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            content_type = resp_headers.get("content-type", "")
            if "application/json" in content_type:
                try:
                    return resp.status, resp_headers, json.loads(raw)
                except json.JSONDecodeError:
                    return resp.status, resp_headers, raw
            return resp.status, resp_headers, raw
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        resp_headers = {k.lower(): v for k, v in exc.headers.items()}
        content_type = resp_headers.get("content-type", "")
        if "application/json" in content_type:
            try:
                return exc.code, resp_headers, json.loads(raw)
            except json.JSONDecodeError:
                pass
        return exc.code, resp_headers, raw
    except urllib.error.URLError as exc:
        return 0, {}, str(exc.reason)


def run_checks(base_url: str) -> list[CheckResult]:
    """Execute all smoke checks and return results."""
    results: list[CheckResult] = []

    def check(name: str, passed: bool, detail: str = "") -> None:
        icon = "✓" if passed else "✗"
        status = "PASS" if passed else "FAIL"
        print(f"  {icon}  [{status}] {name}" + (f" — {detail}" if detail else ""))
        results.append(CheckResult(name=name, passed=passed, detail=detail))

    print(f"\n{'=' * 60}")
    print(f"RUKO Smoke Tests — {base_url}")
    print(f"{'=' * 60}")

    # 1. Main application returns HTTP 200 and HTML.
    status, _, body = fetch(f"{base_url}/")
    check("GET / returns HTTP 200", status == 200, f"status={status}")
    check(
        "GET / returns HTML document",
        isinstance(body, str) and "<!doctype html" in body.lower(),
        "content check",
    )

    # 2. SPA routes return the frontend (SPA fallback).
    for spa_route in (
        "/system",
        "/settings/accessibility",
        "/ui-preview",
        "/login",
        "/register",
        "/protect",
        "/guardian",
        "/settings/profile",
        "/settings/privacy",
    ):
        status, _, body = fetch(f"{base_url}{spa_route}")
        check(f"GET {spa_route} returns HTTP 200", status == 200, f"status={status}")
        check(
            f"GET {spa_route} returns HTML (SPA routing)",
            isinstance(body, str) and "<!doctype html" in body.lower(),
            "content check",
        )

    # 3. Health endpoint + X-Request-ID header.
    status, resp_headers, body = fetch(f"{base_url}/api/health")
    check("GET /api/health returns HTTP 200", status == 200, f"status={status}")
    check(
        "GET /api/health includes X-Request-ID header",
        bool(resp_headers.get("x-request-id")),
        resp_headers.get("x-request-id", "missing"),
    )
    is_dict = isinstance(body, dict)
    check("GET /api/health returns JSON", is_dict, "content-type")
    if is_dict:
        health = body  # type: ignore[assignment]
        check(
            "/api/health contains 'status' field",
            "status" in health,
            str(health.get("status")),
        )
        check(
            "/api/health contains 'version' field",
            "version" in health,
            str(health.get("version")),
        )

    # 4. Caller-supplied X-Request-ID propagation.
    caller_id = "12345678-1234-4123-8123-1234567890ab"
    status, resp_headers, _ = fetch(
        f"{base_url}/api/health",
        headers={"X-Request-ID": caller_id},
    )
    check(
        "Caller X-Request-ID is propagated",
        status == 200 and resp_headers.get("x-request-id") == caller_id,
        resp_headers.get("x-request-id", "missing"),
    )

    # 5. Capabilities endpoint.
    status, _, body = fetch(f"{base_url}/api/capabilities")
    check("GET /api/capabilities returns HTTP 200", status == 200, f"status={status}")
    is_dict = isinstance(body, dict)
    check("GET /api/capabilities returns JSON", is_dict, "content-type")
    if is_dict:
        caps = body  # type: ignore[assignment]
        check(
            "/api/capabilities contains 'capabilities' list",
            isinstance(caps.get("capabilities"), list),
            f"count={len(caps.get('capabilities', []))}",
        )

    # 5b. Unauthenticated /api/auth/me returns 401 AUTHENTICATION_REQUIRED.
    status, _, body = fetch(f"{base_url}/api/auth/me")
    check("Unauthenticated GET /api/auth/me returns HTTP 401", status == 401, f"status={status}")
    err_me = body.get("error") if isinstance(body, dict) else None
    check(
        "Unauthenticated /api/auth/me returns AUTHENTICATION_REQUIRED",
        isinstance(err_me, dict) and err_me.get("code") == "AUTHENTICATION_REQUIRED",
        str(err_me.get("code")) if isinstance(err_me, dict) else "invalid body",
    )

    # 6. Unknown API route returns standardized JSON 404 with correlation ID.
    status, resp_headers, body = fetch(
        f"{base_url}/api/nonexistent-endpoint",
        headers={"X-Request-ID": caller_id},
    )
    check("Unknown /api/* route returns 404", status == 404, f"status={status}")
    err_obj = body.get("error") if isinstance(body, dict) else None
    check(
        "Unknown /api/* route returns standardized JSON error",
        isinstance(err_obj, dict)
        and err_obj.get("code") == "NOT_FOUND"
        and bool(err_obj.get("message")),
        str(err_obj.get("code")) if isinstance(err_obj, dict) else "invalid body",
    )
    check(
        "Unknown /api/* error includes request correlation",
        isinstance(err_obj, dict)
        and err_obj.get("request_id") == caller_id
        and resp_headers.get("x-request-id") == caller_id,
        str(err_obj.get("request_id")) if isinstance(err_obj, dict) else "missing",
    )

    # 7. Missing static assets return 404 instead of React HTML.
    status, _, body = fetch(f"{base_url}/assets/nonexistent-bundle.js")
    check(
        "Missing /assets/* file returns HTTP 404",
        status == 404 and not (isinstance(body, str) and "<!doctype html" in body.lower()),
        f"status={status}",
    )
    status, _, body = fetch(f"{base_url}/nonexistent-asset.js")
    check(
        "Missing root static asset returns HTTP 404",
        status == 404 and not (isinstance(body, str) and "<!doctype html" in body.lower()),
        f"status={status}",
    )

    # 8. API docs endpoints (/docs and /openapi.json).
    status, _, body = fetch(f"{base_url}/docs")
    check(
        "GET /docs returns HTTP 200 HTML",
        status == 200 and isinstance(body, str) and "swagger" in body.lower(),
        f"status={status}",
    )
    status, _, body = fetch(f"{base_url}/openapi.json")
    check(
        "GET /openapi.json returns HTTP 200 OpenAPI JSON",
        status == 200 and isinstance(body, dict) and "openapi" in body,
        f"status={status}",
    )

    return results


def main() -> int:
    base_url = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else DEFAULT_BASE_URL

    results = run_checks(base_url)

    passed = sum(1 for r in results if r.passed)
    failed = sum(1 for r in results if not r.passed)

    print(f"\n{'=' * 60}")
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)

    if failed > 0:
        print("\n✗  Smoke tests FAILED. Review the failures above.")
        return 1

    print("\n✓  All smoke tests passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
