from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.user import User
from app.core.audit import record_audit_event
from app.repositories.assets import technology_repository as repo
from app.services.assets import access


def list_technologies(db: Session, asset_id: int, user: User, search: str | None = None):
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)
    return repo.list_for_asset(db, asset_id, search=search)


def create_technology(db: Session, asset_id: int, payload, user: User):
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)

    row = repo.create(
        db, asset_id=asset_id, name=payload.name, version=payload.version,
        vendor=payload.vendor, notes=payload.notes, created_by=user.id,
    )
    record_audit_event(
        db, actor_user_id=user.id, action="asset.technology.create",
        resource_type="asset", resource_id=asset_id, metadata={"technology_id": row.id, "name": row.name},
    )
    return row


def update_technology(db: Session, asset_id: int, technology_id: int, payload, user: User):
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)

    row = repo.get(db, asset_id, technology_id)
    if not row:
        raise HTTPException(status_code=404, detail="Technology not found")

    fields = payload.model_dump(exclude_unset=True)
    row = repo.update(db, row, fields)

    if fields:
        record_audit_event(
            db, actor_user_id=user.id, action="asset.technology.update",
            resource_type="asset", resource_id=asset_id, metadata={"technology_id": row.id},
        )
    return row


def delete_technology(db: Session, asset_id: int, technology_id: int, user: User) -> None:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)

    row = repo.get(db, asset_id, technology_id)
    if not row:
        raise HTTPException(status_code=404, detail="Technology not found")

    repo.delete(db, row)
    record_audit_event(
        db, actor_user_id=user.id, action="asset.technology.delete",
        resource_type="asset", resource_id=asset_id, metadata={"technology_id": technology_id},
    )
