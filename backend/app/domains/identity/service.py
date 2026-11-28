"""RUKO Identity — Account registration and profile management service."""

from __future__ import annotations

from app.core.exceptions import ConflictError, ErrorCode
from app.database.models.user import User
from app.domains.audit.service import record_audit_event
from app.domains.identity.schemas import (
    RegisterRequest,
    UpdateProfileRequest,
    UserPublicResponse,
    UserRole,
)
from app.security.passwords import hash_password
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


def to_public_user(user: User) -> UserPublicResponse:
    """Map ORM User to safe public response schema."""
    return UserPublicResponse(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        role=UserRole(user.role),
        preferred_locale=user.preferred_locale,
        is_active=user.is_active,
        created_at=user.created_at,
    )


def register_user(
    db: Session,
    payload: RegisterRequest,
    *,
    request_id: str | None = None,
) -> User:
    """Create a new elder or guardian account with Argon2id password hashing."""
    existing = db.query(User).filter(User.username == payload.username).one_or_none()
    if existing is not None:
        raise ConflictError(
            code=ErrorCode.USERNAME_UNAVAILABLE,
            message="That username is not available.",
        )

    user = User(
        username=payload.username,
        display_name=payload.display_name,
        password_hash=hash_password(payload.password),
        role=payload.role.value,
        preferred_locale=payload.preferred_locale,
        is_active=True,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            code=ErrorCode.USERNAME_UNAVAILABLE,
            message="That username is not available.",
        ) from exc

    record_audit_event(
        db,
        actor_user_id=user.id,
        event_type="account_created",
        resource_type="user",
        resource_id=user.id,
        request_id=request_id,
        safe_metadata={"role": user.role, "locale": user.preferred_locale},
    )
    db.commit()
    db.refresh(user)
    return user


def update_user_profile(
    db: Session,
    user: User,
    payload: UpdateProfileRequest,
) -> User:
    """Update permitted profile fields for the authenticated user."""
    if payload.display_name is not None:
        user.display_name = payload.display_name
    if payload.preferred_locale is not None:
        user.preferred_locale = payload.preferred_locale

    db.commit()
    db.refresh(user)
    return user
