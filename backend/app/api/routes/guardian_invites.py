"""RUKO API — Guardian pairing invite routes (/api/guardians/invites)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.exceptions import ErrorCode
from app.core.features import phase3_dependency
from app.database.session import get_db
from app.domains.guardians.schemas import (
    PairingInviteCreatedResponse,
    PairingInviteListResponse,
)
from app.domains.guardians.service import (
    create_pairing_invite,
    list_pairing_invites,
    revoke_pairing_invite,
)
from app.security.authorization import (
    AuthenticatedContext,
    require_csrf,
    require_elder,
)
from app.security.rate_limiting import rate_limiter

router = APIRouter(
    prefix="/guardians/invites",
    tags=["Guardian Pairing"],
    dependencies=[Depends(phase3_dependency("guardian_pairing"))],
)


@router.post("", response_model=PairingInviteCreatedResponse, status_code=201)
def create_invite(
    request: Request,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> PairingInviteCreatedResponse:
    """Create a short-lived pairing invitation (elder only)."""
    elder = require_elder(auth)
    rate_limiter.check_and_record(
        f"invite_create:{elder.id}",
        limit=10,
        window_seconds=600,
        error_code=ErrorCode.PAIRING_RATE_LIMITED,
    )
    invite = create_pairing_invite(
        db,
        elder=elder,
        request_id=getattr(request.state, "request_id", None),
    )
    response.headers["Cache-Control"] = "no-store"
    return invite


@router.get("", response_model=PairingInviteListResponse)
def get_invites(
    response: Response,
    elder=Depends(require_elder),
    db: Session = Depends(get_db),
) -> PairingInviteListResponse:
    """List pairing invitations owned by the authenticated elder (codes redacted)."""
    response.headers["Cache-Control"] = "no-store"
    return PairingInviteListResponse(invites=list_pairing_invites(db, elder.id))


@router.delete("/{invite_id}", status_code=204)
def delete_invite(
    invite_id: str,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> None:
    """Revoke an active pairing invitation (elder only)."""
    elder = require_elder(auth)
    revoke_pairing_invite(db, elder_id=elder.id, invite_id=invite_id)
    response.headers["Cache-Control"] = "no-store"
