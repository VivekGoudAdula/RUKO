"""
RUKO Backend — Centralized API router.

All routes are registered here with the /api prefix.
Route modules must remain thin; business logic lives in services.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import capabilities, health

# Main API router — mounted at /api in main.py
api_router = APIRouter(prefix="/api")

api_router.include_router(health.router)
api_router.include_router(capabilities.router)
