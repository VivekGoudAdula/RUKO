"""RUKO Contacts — Owner-isolated trusted-contact service."""

from __future__ import annotations

from app.core.exceptions import ConflictError, ErrorCode, NotFoundError
from app.database.models.trusted_contact import TrustedContact
from app.domains.audit.service import record_audit_event
from app.domains.contacts.normalization import (
    mask_phone_last_four,
    normalize_phone_number,
)
from app.domains.contacts.schemas import (
    TrustedContactCreateRequest,
    TrustedContactResponse,
    TrustedContactUpdateRequest,
)
from app.security.installation_keys import hmac_phone_number
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


def to_contact_response(contact: TrustedContact) -> TrustedContactResponse:
    """Map ORM contact to safe masked public response."""
    return TrustedContactResponse(
        id=contact.id,
        display_name=contact.display_name,
        relationship=contact.relationship,
        masked_phone=mask_phone_last_four(contact.phone_last_four),
        created_at=contact.created_at,
        updated_at=contact.updated_at,
    )


def list_trusted_contacts(
    db: Session, owner_id: str, limit: int = 100
) -> list[TrustedContactResponse]:
    """List trusted contacts belonging strictly to `owner_id`."""
    rows = (
        db.query(TrustedContact)
        .filter(TrustedContact.owner_id == owner_id)
        .order_by(TrustedContact.display_name.asc())
        .limit(limit)
        .all()
    )
    return [to_contact_response(r) for r in rows]


def get_trusted_contact_for_owner(db: Session, owner_id: str, contact_id: str) -> TrustedContact:
    """Return contact only if owned by `owner_id` (404 otherwise)."""
    contact = (
        db.query(TrustedContact)
        .filter(
            TrustedContact.id == contact_id,
            TrustedContact.owner_id == owner_id,
        )
        .one_or_none()
    )
    if contact is None:
        raise NotFoundError("Trusted contact not found.")
    return contact


def create_trusted_contact(
    db: Session,
    *,
    owner_id: str,
    payload: TrustedContactCreateRequest,
    request_id: str | None = None,
) -> TrustedContactResponse:
    """Normalize phone number, derive keyed HMAC fingerprint, and store contact."""
    e164, last_four = normalize_phone_number(payload.phone_number)
    fingerprint = hmac_phone_number(e164)

    existing = (
        db.query(TrustedContact)
        .filter(
            TrustedContact.owner_id == owner_id,
            TrustedContact.phone_fingerprint == fingerprint,
        )
        .one_or_none()
    )
    if existing is not None:
        raise ConflictError(
            code=ErrorCode.CONTACT_ALREADY_EXISTS,
            message="A trusted contact with this telephone number already exists.",
        )

    contact = TrustedContact(
        owner_id=owner_id,
        display_name=payload.display_name,
        relationship=payload.relationship,
        phone_fingerprint=fingerprint,
        phone_last_four=last_four,
    )
    db.add(contact)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            code=ErrorCode.CONTACT_ALREADY_EXISTS,
            message="A trusted contact with this telephone number already exists.",
        ) from exc

    record_audit_event(
        db,
        actor_user_id=owner_id,
        event_type="trusted_contact_created",
        resource_type="trusted_contact",
        resource_id=contact.id,
        request_id=request_id,
    )
    db.commit()
    db.refresh(contact)
    return to_contact_response(contact)


def update_trusted_contact(
    db: Session,
    *,
    owner_id: str,
    contact_id: str,
    payload: TrustedContactUpdateRequest,
    request_id: str | None = None,
) -> TrustedContactResponse:
    """Update a trusted contact owned by `owner_id`."""
    contact = get_trusted_contact_for_owner(db, owner_id, contact_id)

    if payload.display_name is not None:
        contact.display_name = payload.display_name
    if payload.relationship is not None:
        contact.relationship = payload.relationship
    if payload.phone_number is not None:
        e164, last_four = normalize_phone_number(payload.phone_number)
        new_fp = hmac_phone_number(e164)
        duplicate = (
            db.query(TrustedContact)
            .filter(
                TrustedContact.owner_id == owner_id,
                TrustedContact.phone_fingerprint == new_fp,
                TrustedContact.id != contact.id,
            )
            .one_or_none()
        )
        if duplicate is not None:
            raise ConflictError(
                code=ErrorCode.CONTACT_ALREADY_EXISTS,
                message="A trusted contact with this telephone number already exists.",
            )
        contact.phone_fingerprint = new_fp
        contact.phone_last_four = last_four

    record_audit_event(
        db,
        actor_user_id=owner_id,
        event_type="trusted_contact_updated",
        resource_type="trusted_contact",
        resource_id=contact.id,
        request_id=request_id,
    )
    db.commit()
    db.refresh(contact)
    return to_contact_response(contact)


def delete_trusted_contact(
    db: Session,
    *,
    owner_id: str,
    contact_id: str,
    request_id: str | None = None,
) -> None:
    """Delete a trusted contact and its fingerprint."""
    contact = get_trusted_contact_for_owner(db, owner_id, contact_id)
    db.delete(contact)
    record_audit_event(
        db,
        actor_user_id=owner_id,
        event_type="trusted_contact_deleted",
        resource_type="trusted_contact",
        resource_id=contact_id,
        request_id=request_id,
    )
    db.commit()


def find_trusted_contact(
    db: Session,
    *,
    owner_id: str,
    normalized_phone: str,
) -> TrustedContact | None:
    """
    Internal helper for Module 03 incoming-call matching.

    Requires an E.164 normalized number and scopes lookup strictly to `owner_id`.
    """
    fingerprint = hmac_phone_number(normalized_phone)
    return (
        db.query(TrustedContact)
        .filter(
            TrustedContact.owner_id == owner_id,
            TrustedContact.phone_fingerprint == fingerprint,
        )
        .one_or_none()
    )
