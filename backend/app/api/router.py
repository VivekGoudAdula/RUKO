"""
RUKO Backend — Centralized API router.

All routes are registered here with the /api prefix.
Route modules must remain thin; business logic lives in services.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import (
    auth,
    calls,
    capabilities,
    consents,
    evaluation,
    guardian_alerts,
    guardian_invites,
    guardian_links,
    health,
    interrupt,
    protection_sessions,
    rescue,
    sense,
    takeover,
    trusted_contacts,
    users,
    voice,
)

api_router = APIRouter(prefix="/api")

api_router.include_router(health.router)
api_router.include_router(capabilities.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(guardian_invites.router)
api_router.include_router(guardian_links.router)
api_router.include_router(trusted_contacts.router)
api_router.include_router(consents.router)
api_router.include_router(protection_sessions.router)
api_router.include_router(calls.router)
api_router.include_router(voice.router)
api_router.include_router(sense.router)
api_router.include_router(interrupt.router)
api_router.include_router(guardian_alerts.router)
api_router.include_router(takeover.router)
api_router.include_router(rescue.router)
api_router.include_router(evaluation.router)
