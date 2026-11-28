"""RUKO API — Trusted-contact registry routes (/api/trusted-contacts/*)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.domains.contacts.schemas import (
    TrustedContactCreateRequest,
    TrustedContactListResponse,
    TrustedContactResponse,
    TrustedContactUpdateRequest,
)
from app.domains.contacts.service import (
    create_trusted_contact,
    delete_trusted_contact,
    get_trusted_contact_for_owner,
    list_trusted_contacts,
    to_contact_response,
    update_trusted_contact,
)
from app.security.authorization import (
    AuthenticatedContext,
    require_csrf,
    require_elder,
)

router = APIRouter(prefix="/trusted-contacts", tags=["Trusted Contacts"])


@router.get("", response_model=TrustedContactListResponse)
def list_contacts(
    response: Response,
    elder=Depends(require_elder),
    db: Session = Depends(get_db),
) -> TrustedContactListResponse:
    """List trusted contacts owned by the authenticated elder."""
    response.headers["Cache-Control"] = "no-store"
    return TrustedContactListResponse(contacts=list_trusted_contacts(db, elder.id))


@router.post("", response_model=TrustedContactResponse, status_code=201)
def create_contact(
    payload: TrustedContactCreateRequest,
    request: Request,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> TrustedContactResponse:
    """Create a trusted contact (elder owner only)."""
    elder = require_elder(auth)
    created = create_trusted_contact(
        db,
        owner_id=elder.id,
        payload=payload,
        request_id=getattr(request.state, "request_id", None),
    )
    response.headers["Cache-Control"] = "no-store"
    return created


@router.get("/{contact_id}", response_model=TrustedContactResponse)
def get_contact(
    contact_id: str,
    response: Response,
    elder=Depends(require_elder),
    db: Session = Depends(get_db),
) -> TrustedContactResponse:
    """Retrieve a single trusted contact owned by the authenticated elder."""
    response.headers["Cache-Control"] = "no-store"
    contact = get_trusted_contact_for_owner(db, elder.id, contact_id)
    return to_contact_response(contact)


@router.patch("/{contact_id}", response_model=TrustedContactResponse)
def patch_contact(
    contact_id: str,
    payload: TrustedContactUpdateRequest,
    request: Request,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> TrustedContactResponse:
    """Update a trusted contact owned by the authenticated elder."""
    elder = require_elder(auth)
    updated = update_trusted_contact(
        db,
        owner_id=elder.id,
        contact_id=contact_id,
        payload=payload,
        request_id=getattr(request.state, "request_id", None),
    )
    response.headers["Cache-Control"] = "no-store"
    return updated


@router.delete("/{contact_id}", status_code=204)
def remove_contact(
    contact_id: str,
    request: Request,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> None:
    """Delete a trusted contact owned by the authenticated elder."""
    elder = require_elder(auth)
    delete_trusted_contact(
        db,
        owner_id=elder.id,
        contact_id=contact_id,
        request_id=getattr(request.state, "request_id", None),
    )
    response.headers["Cache-Control"] = "no-store"
