"""Business logic for the "Services" tab (AssetService rows: HTTP, SSH,
etc.) -- named service_catalog_service to avoid clashing with this
directory's own generic "service layer" terminology."""
from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.asset_service import AssetService, ALLOWED_SERVICE_TYPES, ALLOWED_SERVICE_STATES
from app.models.user import User
from app.core.audit import record_audit_event
from app.repositories.assets import service_repository as repo
from app.services.assets import access


def _validate_type(service_type: str) -> None:
    if service_type not in ALLOWED_SERVICE_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid service_type. Allowed: {', '.join(sorted(ALLOWED_SERVICE_TYPES))}",
        )


def _validate_state(state: str) -> None:
    if state not in ALLOWED_SERVICE_STATES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid state. Allowed: {', '.join(sorted(ALLOWED_SERVICE_STATES))}",
        )


def list_services(db: Session, asset_id: int, user: User, state: str | None = None):
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)
    return repo.list_for_asset(db, asset_id, state=state)


def create_service(db: Session, asset_id: int, payload, user: User) -> AssetService:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)
    _validate_type(payload.service_type)
    state = payload.state or "open"
    _validate_state(state)

    row = repo.create(
        db, asset_id=asset_id, service_type=payload.service_type, port=payload.port,
        protocol=payload.protocol, state=state, banner=payload.banner,
        version=payload.version, notes=payload.notes, created_by=user.id,
    )
    record_audit_event(
        db, actor_user_id=user.id, action="asset.service.create",
        resource_type="asset", resource_id=asset_id, metadata={"service_id": row.id},
    )
    return row


def update_service(db: Session, asset_id: int, service_id: int, payload, user: User) -> AssetService:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)

    row = repo.get(db, asset_id, service_id)
    if not row:
        raise HTTPException(status_code=404, detail="Service not found")

    fields = payload.model_dump(exclude_unset=True)
    if "service_type" in fields and fields["service_type"] is not None:
        _validate_type(fields["service_type"])
    if "state" in fields and fields["state"] is not None:
        _validate_state(fields["state"])

    row = repo.update(db, row, fields)

    if fields:
        record_audit_event(
            db, actor_user_id=user.id, action="asset.service.update",
            resource_type="asset", resource_id=asset_id, metadata={"service_id": row.id},
        )
    return row


def delete_service(db: Session, asset_id: int, service_id: int, user: User) -> None:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)

    row = repo.get(db, asset_id, service_id)
    if not row:
        raise HTTPException(status_code=404, detail="Service not found")

    repo.delete(db, row)
    record_audit_event(
        db, actor_user_id=user.id, action="asset.service.delete",
        resource_type="asset", resource_id=asset_id, metadata={"service_id": service_id},
    )
