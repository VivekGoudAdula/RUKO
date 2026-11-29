"""Focused Module 03 tests: WebSocket auth, signaling isolation, screening, and consent."""

from __future__ import annotations

from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect


def _register_and_login(
    client: TestClient, username: str, role: str, display_name: str
) -> tuple[dict[str, str], str]:
    reg = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "display_name": display_name,
            "password": "mango river lotus bridge",
            "role": role,
            "preferred_locale": "en-IN",
        },
    )
    assert reg.status_code == 201
    login = client.post(
        "/api/auth/login",
        json={"username": username, "password": "mango river lotus bridge"},
    )
    assert login.status_code == 200
    cookie_val = login.cookies.get("ruko_session") or client.cookies.get("ruko_session") or ""
    csrf = client.get("/api/auth/csrf").json()["csrf_token"]
    return {"X-CSRF-Token": csrf, "Cookie": f"ruko_session={cookie_val}"}, cookie_val


def test_websocket_rejects_unauthenticated_and_cross_origin(client: TestClient) -> None:
    client.cookies.clear()
    try:
        with client.websocket_connect("/ws/communication"):
            raise AssertionError("Unauthenticated WebSocket must be rejected")
    except WebSocketDisconnect as exc:
        assert exc.code == 4401

    headers, _ = _register_and_login(client, "ws_elder", "elder", "WS Elder")
    assert "X-CSRF-Token" in headers
    try:
        with client.websocket_connect(
            "/ws/communication",
            headers={"Origin": "https://evil.example", "Cookie": headers["Cookie"]},
        ):
            raise AssertionError("Cross-origin WebSocket must be rejected")
    except WebSocketDisconnect as exc:
        assert exc.code == 4401


def test_ice_config_requires_auth(client: TestClient) -> None:
    fresh = TestClient(client.app)
    unauth = fresh.get("/api/calls/ice-config")
    assert unauth.status_code == 401

    _register_and_login(fresh, "ice_user", "elder", "Ice User")
    authed = fresh.get("/api/calls/ice-config")
    assert authed.status_code == 200
    assert len(authed.json()["ice_servers"]) >= 1


def test_call_screening_signaling_isolation_and_consent(client: TestClient) -> None:
    elder_hdrs, elder_cookie = _register_and_login(client, "asha_m03", "elder", "Asha Devi")
    caller_hdrs, caller_cookie = _register_and_login(client, "meera_m03", "guardian", "Meera")
    stranger_hdrs, stranger_cookie = _register_and_login(
        client, "stranger_m03", "guardian", "Stranger"
    )

    # Add Meera's demo phone to Asha's trusted contacts.
    contact = client.post(
        "/api/trusted-contacts",
        json={
            "display_name": "Meera",
            "relationship": "Daughter",
            "phone_number": "9876543210",
        },
        headers=elder_hdrs,
    )
    assert contact.status_code == 201

    with (
        client.websocket_connect(
            "/ws/communication", headers={"Cookie": f"ruko_session={elder_cookie}"}
        ) as elder_ws,
        client.websocket_connect(
            "/ws/communication", headers={"Cookie": f"ruko_session={caller_cookie}"}
        ) as caller_ws,
        client.websocket_connect(
            "/ws/communication", headers={"Cookie": f"ruko_session={stranger_cookie}"}
        ) as stranger_ws,
    ):
        # 1. Caller initiates call -> Elder receives call.incoming with familiar_contact screening.
        call_res = client.post(
            "/api/calls",
            json={
                "recipient_username": "asha_m03",
                "caller_phone_number": "9876543210",
            },
            headers=caller_hdrs,
        )
        assert call_res.status_code == 201
        call_data = call_res.json()
        call_id = call_data["id"]
        assert call_data["screening_status"] == "familiar_contact"
        assert call_data["matched_contact_name"] == "Meera"

        incoming = elder_ws.receive_json()
        assert incoming["type"] == "call.incoming"
        assert incoming["call_id"] == call_id

        # 2. Stranger cannot view or signal into the call.
        stranger_get = client.get(f"/api/calls/{call_id}", headers=stranger_hdrs)
        assert stranger_get.status_code == 403, stranger_get.text
        stranger_ws.send_json(
            {
                "type": "call.offer",
                "call_id": call_id,
                "payload": {"type": "offer", "sdp": "v=0 fake"},
            }
        )
        stranger_err = stranger_ws.receive_json()
        assert stranger_err["type"] == "call.error"

        # 3. Answering with RUKO without monitoring consent returns CONSENT_REQUIRED.
        elder_ws.send_json(
            {
                "type": "call.accept",
                "call_id": call_id,
                "payload": {"protection_requested": True},
            }
        )
        consent_err = elder_ws.receive_json()
        assert consent_err["type"] == "call.error"
        assert consent_err["payload"]["code"] == "CONSENT_REQUIRED"

        # 4. Grant monitoring consent and accept with RUKO -> creates ProtectionSession.
        consent_ok = client.patch(
            "/api/consents/protection_monitoring",
            json={"granted": True, "policy_version": "prototype-v1"},
            headers=elder_hdrs,
        )
        assert consent_ok.status_code == 200

        elder_ws.send_json(
            {
                "type": "call.accept",
                "call_id": call_id,
                "payload": {"protection_requested": True},
            }
        )
        caller_accepted = caller_ws.receive_json()
        elder_accepted = elder_ws.receive_json()
        assert caller_accepted["type"] == "call.accepted"
        assert elder_accepted["payload"]["protection_requested"] is True
        assert elder_accepted["payload"]["protection_session_id"] is not None

        # 5. Caller cannot toggle elder's protection preference.
        caller_ws.send_json(
            {
                "type": "call.protection_changed",
                "call_id": call_id,
                "payload": {"protection_requested": False},
            }
        )
        caller_err = caller_ws.receive_json()
        assert caller_err["type"] == "call.error"

        # 6. SDP offer/answer relay reaches peer only.
        caller_ws.send_json(
            {
                "type": "call.offer",
                "call_id": call_id,
                "payload": {"type": "offer", "sdp": "v=0 real-offer"},
            }
        )
        relayed_offer = elder_ws.receive_json()
        assert relayed_offer["type"] == "call.offer"
        assert relayed_offer["payload"]["sdp"] == "v=0 real-offer"

        # 7. End call notifies both participants.
        elder_ws.send_json({"type": "call.end", "call_id": call_id, "payload": {}})
        c_end = caller_ws.receive_json()
        e_end = elder_ws.receive_json()
        assert c_end["type"] == "call.ended"
        assert e_end["payload"]["status"] == "ended"
