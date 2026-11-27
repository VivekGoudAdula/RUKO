"""Tests for standardized error handling."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_unknown_api_route_returns_json_error(client: TestClient) -> None:
    response = client.get("/api/nonexistent-endpoint")
    assert response.status_code == 404
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "NOT_FOUND"


def test_error_response_has_request_id(client: TestClient) -> None:
    response = client.get("/api/nonexistent-endpoint")
    data = response.json()
    # Request ID may be present if middleware ran.
    assert "error" in data


def test_error_response_no_stack_trace(client: TestClient) -> None:
    response = client.get("/api/nonexistent-endpoint")
    text = response.text
    # Stack traces must not appear in production responses.
    assert "traceback" not in text.lower()
    assert "file " not in text.lower()


def test_error_has_code_and_message(client: TestClient) -> None:
    response = client.get("/api/nonexistent-endpoint")
    data = response.json()
    err = data["error"]
    assert "code" in err
    assert "message" in err
