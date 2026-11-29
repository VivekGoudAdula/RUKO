"""Tests for GET /api/capabilities."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_capabilities_returns_200(client: TestClient) -> None:
    response = client.get("/api/capabilities")
    assert response.status_code == 200


def test_capabilities_response_schema(client: TestClient) -> None:
    data = client.get("/api/capabilities").json()
    assert "version" in data
    assert "mode" in data
    assert "capabilities" in data
    assert isinstance(data["capabilities"], list)


def test_capabilities_backend_api_is_available(client: TestClient) -> None:
    data = client.get("/api/capabilities").json()
    caps = {c["id"]: c for c in data["capabilities"]}
    assert "backend_api" in caps
    assert caps["backend_api"]["status"] == "available"


def test_capabilities_implemented_modules_registered(client: TestClient) -> None:
    """Modules 00-10 capabilities must be registered with valid runtime statuses."""
    data = client.get("/api/capabilities").json()
    caps = {c["id"]: c for c in data["capabilities"]}

    expected_registered = [
        "voice_calling",
        "speech_to_text",
        "coercion_detection",
        "spoken_intervention",
        "guardian_alerts",
        "ai_call_takeover",
        "incident_reporting",
        "evaluation_lab",
    ]
    valid_statuses = {"available", "disabled", "initializing", "degraded", "unavailable"}
    for cap_id in expected_registered:
        assert cap_id in caps, f"Capability '{cap_id}' missing from registry"
        assert (
            caps[cap_id]["status"] in valid_statuses
        ), f"Capability '{cap_id}' has unexpected status: {caps[cap_id]['status']}"


def test_capabilities_all_have_required_fields(client: TestClient) -> None:
    data = client.get("/api/capabilities").json()
    for cap in data["capabilities"]:
        assert "id" in cap
        assert "name" in cap
        assert "status" in cap
        assert "required" in cap


def test_capabilities_version_matches_health(client: TestClient) -> None:
    health = client.get("/api/health").json()
    caps = client.get("/api/capabilities").json()
    assert caps["version"] == health["version"]


def test_provider_key_does_not_alter_local_capability_status(
    client: TestClient,
) -> None:
    """
    Setting an external API key env var must not alter local-only capability statuses.
    """
    import os

    before = {c["id"]: c["status"] for c in client.get("/api/capabilities").json()["capabilities"]}
    os.environ["OPENAI_API_KEY"] = "sk-fake-key-for-test"
    try:
        after = {
            c["id"]: c["status"] for c in client.get("/api/capabilities").json()["capabilities"]
        }
        assert after["coercion_detection"] == before["coercion_detection"]
        assert after["backend_api"] == before["backend_api"]
    finally:
        os.environ.pop("OPENAI_API_KEY", None)
