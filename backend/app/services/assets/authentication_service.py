"""Business logic for the Authentication tab. Enforces the metadata-only
design at the boundary too: `test_accounts` entries are coerced to plain
dicts of {username, role} before persisting -- there is no code path here
that ever accepts or stores a password/secret field."""
from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.asset_authentication import AssetAuthentication, ALLOWED_AUTH_TYPES
from app.models.user import User
from app.core.audit import record_audit_event
from app.repositories.assets import authentication_repository as repo
from app.services.assets import access


def _validate_auth_type(auth_type: str) -> None:
    if auth_type not in ALLOWED_AUTH_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid auth_type. Allowed: {', '.join(sorted(ALLOWED_AUTH_TYPES))}",
        )


def _serialize_test_accounts(accounts) -> list[dict] | None:
    if accounts is None:
        return None
    return [{"username": a.username, "role": a.role} for a in accounts]


def list_authentication(db: Session, asset_id: int, user: User):
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)
    return repo.list_for_asset(db, asset_id)


def create_authentication(db: Session, asset_id: int, payload, user: User) -> AssetAuthentication:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)
    _validate_auth_type(payload.auth_type)

    row = repo.create(
        db, asset_id=asset_id, login_url=payload.login_url, auth_type=payload.auth_type,
        roles=payload.roles, test_accounts=_serialize_test_accounts(payload.test_accounts),
        mfa_enabled=payload.mfa_enabled or False, notes=payload.notes, created_by=user.id,
    )
    record_audit_event(
        db, actor_user_id=user.id, action="asset.authentication.create",
        resource_type="asset", resource_id=asset_id, metadata={"authentication_id": row.id},
    )
    return row


def update_authentication(db: Session, asset_id: int, auth_id: int, payload, user: User) -> AssetAuthentication:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)

    row = repo.get(db, asset_id, auth_id)
    if not row:
        raise HTTPException(status_code=404, detail="Authentication record not found")

    fields = payload.model_dump(exclude_unset=True)
    if "auth_type" in fields and fields["auth_type"] is not None:
        _validate_auth_type(fields["auth_type"])
    if "test_accounts" in fields and fields["test_accounts"] is not None:
        fields["test_accounts"] = [
            {"username": a["username"], "role": a.get("role")} for a in fields["test_accounts"]
        ]

    row = repo.update(db, row, fields)

    if fields:
        record_audit_event(
            db, actor_user_id=user.id, action="asset.authentication.update",
            resource_type="asset", resource_id=asset_id, metadata={"authentication_id": row.id},
        )
    return row


def delete_authentication(db: Session, asset_id: int, auth_id: int, user: User) -> None:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)

    row = repo.get(db, asset_id, auth_id)
    if not row:
        raise HTTPException(status_code=404, detail="Authentication record not found")

    repo.delete(db, row)
    record_audit_event(
        db, actor_user_id=user.id, action="asset.authentication.delete",
        resource_type="asset", resource_id=asset_id, metadata={"authentication_id": auth_id},
    )
