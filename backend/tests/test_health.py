"""Tests for GET /api/health."""

from __future__ import annotations

from datetime import datetime

from fastapi.testclient import TestClient


def test_health_returns_200(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200


def test_health_response_schema(client: TestClient) -> None:
    data = client.get("/api/health").json()
    assert "status" in data
    assert "service" in data
    assert "version" in data
    assert "mode" in data
    assert "timestamp" in data


def test_health_status_is_healthy(client: TestClient) -> None:
    data = client.get("/api/health").json()
    assert data["status"] == "healthy"


def test_health_service_name(client: TestClient) -> None:
    data = client.get("/api/health").json()
    assert data["service"] == "ruko-api"


def test_health_version_present(client: TestClient) -> None:
    data = client.get("/api/health").json()
    assert data["version"] == "0.1.0"


def test_health_timestamp_is_timezone_aware(client: TestClient) -> None:
    data = client.get("/api/health").json()
    ts = data["timestamp"]
    # Pydantic serializes with +00:00; FastAPI may also emit Z.
    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    assert dt.tzinfo is not None


def test_health_no_secrets_in_response(client: TestClient) -> None:
    text = client.get("/api/health").text
    forbidden = ["api_key", "password", "secret", "token", "credential"]
    for word in forbidden:
        assert word not in text.lower(), f"Response must not contain '{word}'"


def test_health_includes_request_id_header(client: TestClient) -> None:
    response = client.get("/api/health")
    assert "x-request-id" in response.headers


def test_health_works_without_env_file(client: TestClient) -> None:
    """
    The session-scoped client starts without reading a .env file
    (conftest.py sets defaults). This test simply confirms liveness.
    """
    response = client.get("/api/health")
    assert response.status_code == 200
