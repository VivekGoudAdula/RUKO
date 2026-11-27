"""Tests for request correlation middleware."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_response_includes_request_id_header(client: TestClient) -> None:
    response = client.get("/api/health")
    assert "x-request-id" in response.headers


def test_valid_incoming_correlation_id_is_propagated(client: TestClient) -> None:
    custom_id = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
    response = client.get("/api/health", headers={"X-Request-ID": custom_id})
    assert response.headers.get("x-request-id") == custom_id


def test_malformed_correlation_id_is_replaced(client: TestClient) -> None:
    """
    A malformed correlation ID must not be propagated verbatim.
    A new valid UUID must be generated instead.
    """
    malformed = "<script>alert(1)</script>"
    response = client.get("/api/health", headers={"X-Request-ID": malformed})
    returned_id = response.headers.get("x-request-id", "")
    assert returned_id != malformed
    assert len(returned_id) > 0


def test_request_id_generated_when_absent(client: TestClient) -> None:
    response = client.get("/api/health")
    request_id = response.headers.get("x-request-id", "")
    # Basic UUID format check.
    assert len(request_id) == 36
    assert request_id.count("-") == 4
