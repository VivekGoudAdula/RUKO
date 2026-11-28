"""RUKO API — User profile routes (/api/users/*)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.domains.identity.schemas import UpdateProfileRequest, UserPublicResponse
from app.domains.identity.service import to_public_user, update_user_profile
from app.security.authorization import AuthenticatedContext, require_csrf

router = APIRouter(prefix="/users", tags=["Users"])


@router.patch("/me", response_model=UserPublicResponse)
def patch_my_profile(
    payload: UpdateProfileRequest,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> UserPublicResponse:
    """Update permitted profile fields for the authenticated user."""
    updated = update_user_profile(db, auth.user, payload)
    response.headers["Cache-Control"] = "no-store"
    return to_public_user(updated)
