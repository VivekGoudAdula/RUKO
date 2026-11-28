"""RUKO Consent — Privacy-preserving default consent management service."""

from __future__ import annotations

from app.database.models.consent import ConsentRecord
from app.domains.audit.service import record_audit_event
from app.domains.consent.schemas import (
    CURRENT_POLICY_VERSION,
    ConsentHistoryItem,
    ConsentScope,
    EffectiveConsentItem,
)
from app.utils.timestamps import utcnow
from sqlalchemy.orm import Session


def get_effective_consents(db: Session, user_id: str) -> list[EffectiveConsentItem]:
    """
    Return effective consent for every supported scope.

    Privacy-preserving default: any scope without a record defaults to granted=False.
    """
    records = (
        db.query(ConsentRecord)
        .filter(ConsentRecord.user_id == user_id)
        .order_by(ConsentRecord.created_at.desc(), ConsentRecord.id.desc())
        .all()
    )

    latest_by_scope: dict[str, ConsentRecord] = {}
    for rec in records:
        if rec.scope not in latest_by_scope:
            latest_by_scope[rec.scope] = rec

    result: list[EffectiveConsentItem] = []
    for scope in ConsentScope:
        rec = latest_by_scope.get(scope.value)
        if rec is None:
            result.append(
                EffectiveConsentItem(
                    scope=scope,
                    granted=False,
                    policy_version=CURRENT_POLICY_VERSION,
                    updated_at=None,
                )
            )
        else:
            result.append(
                EffectiveConsentItem(
                    scope=scope,
                    granted=rec.granted and rec.revoked_at is None,
                    policy_version=rec.policy_version,
                    updated_at=rec.revoked_at or rec.created_at,
                )
            )
    return result


def get_consent_snapshot(db: Session, user_id: str) -> dict[str, bool]:
    """Return a dict mapping scope string -> current granted bool."""
    return {item.scope.value: item.granted for item in get_effective_consents(db, user_id)}


def is_consent_granted(db: Session, user_id: str, scope: ConsentScope) -> bool:
    """Return True only if the latest record for `scope` is actively granted."""
    latest = (
        db.query(ConsentRecord)
        .filter(
            ConsentRecord.user_id == user_id,
            ConsentRecord.scope == scope.value,
        )
        .order_by(ConsentRecord.created_at.desc(), ConsentRecord.id.desc())
        .first()
    )
    if latest is None:
        return False
    return bool(latest.granted and latest.revoked_at is None)


def set_consent(
    db: Session,
    *,
    user_id: str,
    scope: ConsentScope,
    granted: bool,
    policy_version: str,
    request_id: str | None = None,
) -> EffectiveConsentItem:
    """Append a consent grant or revocation entry."""
    now = utcnow()
    record = ConsentRecord(
        user_id=user_id,
        scope=scope.value,
        granted=granted,
        policy_version=policy_version,
        created_at=now,
        revoked_at=None if granted else now,
    )
    db.add(record)

    record_audit_event(
        db,
        actor_user_id=user_id,
        event_type="consent_granted" if granted else "consent_revoked",
        resource_type="consent",
        resource_id=scope.value,
        request_id=request_id,
        safe_metadata={"scope": scope.value, "policy_version": policy_version},
    )
    db.commit()
    return EffectiveConsentItem(
        scope=scope,
        granted=granted,
        policy_version=policy_version,
        updated_at=now,
    )


def get_consent_history(db: Session, user_id: str, limit: int = 100) -> list[ConsentHistoryItem]:
    """Return auditable consent history for `user_id`."""
    rows = (
        db.query(ConsentRecord)
        .filter(ConsentRecord.user_id == user_id)
        .order_by(ConsentRecord.created_at.desc(), ConsentRecord.id.desc())
        .limit(limit)
        .all()
    )
    return [
        ConsentHistoryItem(
            id=row.id,
            scope=ConsentScope(row.scope),
            granted=row.granted,
            policy_version=row.policy_version,
            created_at=row.created_at,
            revoked_at=row.revoked_at,
        )
        for row in rows
    ]
