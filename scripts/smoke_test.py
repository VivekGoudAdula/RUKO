#!/usr/bin/env python3
"""
RUKO — Smoke test script.

Verifies that core HTTP endpoints respond correctly.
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
import urllib.request
import urllib.error
from dataclasses import dataclass, field
from typing import Any

DEFAULT_BASE_URL = "http://localhost:3000"
TIMEOUT_SECONDS = 10


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str = ""


def fetch(url: str, expected_status: int = 200) -> tuple[int, dict[str, Any] | str | None]:
    """
    Perform a GET request and return (status_code, body).

    Returns body as dict if JSON, str if HTML/text, None on error.
    """
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json, text/html"})
        with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            content_type = resp.headers.get("Content-Type", "")
            if "application/json" in content_type:
                try:
                    return resp.status, json.loads(raw)
                except json.JSONDecodeError:
                    return resp.status, raw
            return resp.status, raw
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        content_type = exc.headers.get("Content-Type", "")
        if "application/json" in content_type:
            try:
                return exc.code, json.loads(raw)
            except json.JSONDecodeError:
                pass
        return exc.code, raw
    except urllib.error.URLError as exc:
        return 0, str(exc.reason)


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
    status, body = fetch(f"{base_url}/")
    check(
        "GET / returns HTTP 200",
        status == 200,
        f"status={status}",
    )
    check(
        "GET / returns HTML document",
        isinstance(body, str) and "<!doctype html" in body.lower(),
        "content check",
    )

    # 2. /system returns the frontend (SPA fallback).
    status, body = fetch(f"{base_url}/system")
    check(
        "GET /system returns HTTP 200",
        status == 200,
        f"status={status}",
    )
    check(
        "GET /system returns HTML (SPA routing)",
        isinstance(body, str) and "<!doctype html" in body.lower(),
        "content check",
    )

    # 3. Health endpoint.
    status, body = fetch(f"{base_url}/api/health")
    check("GET /api/health returns HTTP 200", status == 200, f"status={status}")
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

    # 4. Capabilities endpoint.
    status, body = fetch(f"{base_url}/api/capabilities")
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

    # 5. Unknown API route returns JSON 404.
    status, body = fetch(f"{base_url}/api/nonexistent-endpoint", expected_status=404)
    check(
        "Unknown /api/* route returns 404",
        status == 404,
        f"status={status}",
    )
    check(
        "Unknown /api/* route returns JSON error",
        isinstance(body, dict) and "error" in body,
        "structured error",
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
