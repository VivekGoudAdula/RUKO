"""RUKO API — Guardian pairing redemption and link routes (/api/guardians/*)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import ErrorCode
from app.core.features import phase3_dependency
from app.database.models.user import User
from app.database.session import get_db
from app.domains.guardians.schemas import (
    ApproveLinkRequest,
    GuardianLinkListResponse,
    GuardianLinkResponse,
    PairingRedeemRequest,
    UpdatePermissionsRequest,
)
from app.domains.guardians.service import (
    approve_guardian_link,
    get_guardian_link_for_user,
    list_guardian_links,
    redeem_pairing_code,
    reject_guardian_link,
    revoke_guardian_link,
    update_guardian_permissions,
)
from app.security.authorization import (
    AuthenticatedContext,
    get_current_user,
    require_csrf,
    require_elder,
    require_guardian,
)
from app.security.rate_limiting import get_client_key, rate_limiter

router = APIRouter(
    prefix="/guardians",
    tags=["Guardian Links"],
    dependencies=[Depends(phase3_dependency("guardian_pairing"))],
)


@router.post("/pair", response_model=GuardianLinkResponse, status_code=201)
def pair_with_elder(
    payload: PairingRedeemRequest,
    request: Request,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> GuardianLinkResponse:
    """Redeem a pairing code to create a PENDING guardian link (guardian only)."""
    guardian = require_guardian(auth)
    rate_limiter.check_and_record(
        f"pair_redeem:{guardian.id}:{get_client_key(request)}",
        limit=settings.ruko_max_pairing_attempts,
        window_seconds=600,
        error_code=ErrorCode.PAIRING_RATE_LIMITED,
        message="Too many pairing attempts. Please wait before trying again.",
    )
    link = redeem_pairing_code(
        db,
        guardian=guardian,
        raw_code=payload.code,
        request_id=getattr(request.state, "request_id", None),
    )
    response.headers["Cache-Control"] = "no-store"
    return link


@router.get("/links", response_model=GuardianLinkListResponse)
def get_links(
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GuardianLinkListResponse:
    """List guardian relationships for the authenticated elder or guardian."""
    response.headers["Cache-Control"] = "no-store"
    return GuardianLinkListResponse(links=list_guardian_links(db, user))


@router.get("/links/{link_id}", response_model=GuardianLinkResponse)
def get_link(
    link_id: str,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GuardianLinkResponse:
    """Retrieve a single guardian relationship if user is a participant."""
    response.headers["Cache-Control"] = "no-store"
    return get_guardian_link_for_user(db, user, link_id)


@router.post("/links/{link_id}/approve", response_model=GuardianLinkResponse)
def approve_link(
    link_id: str,
    request: Request,
    response: Response,
    payload: ApproveLinkRequest | None = None,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> GuardianLinkResponse:
    """Approve a pending guardian link with selected permissions (elder only)."""
    elder = require_elder(auth)
    link = approve_guardian_link(
        db,
        elder=elder,
        link_id=link_id,
        permissions=payload.permissions if payload else None,
        request_id=getattr(request.state, "request_id", None),
    )
    response.headers["Cache-Control"] = "no-store"
    return link


@router.post("/links/{link_id}/reject", response_model=GuardianLinkResponse)
def reject_link(
    link_id: str,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> GuardianLinkResponse:
    """Reject a pending guardian link (elder only)."""
    elder = require_elder(auth)
    link = reject_guardian_link(db, elder=elder, link_id=link_id)
    response.headers["Cache-Control"] = "no-store"
    return link


@router.patch("/links/{link_id}/permissions", response_model=GuardianLinkResponse)
def patch_link_permissions(
    link_id: str,
    payload: UpdatePermissionsRequest,
    request: Request,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> GuardianLinkResponse:
    """Update granted permission scopes on an active link (elder only)."""
    elder = require_elder(auth)
    link = update_guardian_permissions(
        db,
        elder=elder,
        link_id=link_id,
        permissions=payload.permissions,
        request_id=getattr(request.state, "request_id", None),
    )
    response.headers["Cache-Control"] = "no-store"
    return link


@router.delete("/links/{link_id}", status_code=204)
def delete_link(
    link_id: str,
    request: Request,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> None:
    """Revoke/disconnect a guardian link (elder or guardian participant)."""
    revoke_guardian_link(
        db,
        user=auth.user,
        link_id=link_id,
        request_id=getattr(request.state, "request_id", None),
    )
    response.headers["Cache-Control"] = "no-store"
