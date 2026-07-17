"""Business logic for Parameters. Parameters belong to an Endpoint, but the
module spec also wants a flat, asset-level Parameters tab -- `list_asset_parameters`
serves that view via the join in parameter_repository.list_for_asset."""
from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.asset_parameter import AssetParameter, ALLOWED_PARAMETER_LOCATIONS
from app.models.user import User
from app.core.audit import record_audit_event
from app.repositories.assets import endpoint_repository as endpoint_repo
from app.repositories.assets import parameter_repository as repo
from app.services.assets import access


def _validate_location(location: str) -> None:
    if location not in ALLOWED_PARAMETER_LOCATIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid location. Allowed: {', '.join(sorted(ALLOWED_PARAMETER_LOCATIONS))}",
        )


def _require_endpoint(db: Session, asset_id: int, endpoint_id: int):
    endpoint = endpoint_repo.get(db, asset_id, endpoint_id)
    if not endpoint:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    return endpoint


def list_parameters_for_endpoint(db: Session, asset_id: int, endpoint_id: int, user: User):
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)
    _require_endpoint(db, asset_id, endpoint_id)
    return repo.list_for_endpoint(db, endpoint_id)


def list_parameters_for_asset(db: Session, asset_id: int, user: User) -> list[dict]:
    """Flat asset-level view for the Parameters tab (spans all endpoints)."""
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)
    rows = repo.list_for_asset(db, asset_id)
    return [
        {
            "id": p.id, "endpoint_id": p.endpoint_id, "name": p.name, "location": p.location,
            "param_type": p.param_type, "notes": p.notes, "created_at": p.created_at,
            "endpoint_url": endpoint_url,
        }
        for p, endpoint_url in rows
    ]


def create_parameter(db: Session, asset_id: int, endpoint_id: int, payload, user: User) -> AssetParameter:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)
    _require_endpoint(db, asset_id, endpoint_id)
    _validate_location(payload.location)

    row = repo.create(
        db, endpoint_id=endpoint_id, name=payload.name, location=payload.location,
        param_type=payload.param_type, notes=payload.notes, created_by=user.id,
    )
    record_audit_event(
        db, actor_user_id=user.id, action="asset.parameter.create",
        resource_type="asset", resource_id=asset_id,
        metadata={"endpoint_id": endpoint_id, "parameter_id": row.id, "name": row.name},
    )
    return row


def update_parameter(db: Session, asset_id: int, endpoint_id: int, parameter_id: int, payload, user: User) -> AssetParameter:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)
    _require_endpoint(db, asset_id, endpoint_id)

    row = repo.get(db, endpoint_id, parameter_id)
    if not row:
        raise HTTPException(status_code=404, detail="Parameter not found")

    fields = payload.model_dump(exclude_unset=True)
    if "location" in fields and fields["location"] is not None:
        _validate_location(fields["location"])

    row = repo.update(db, row, fields)

    if fields:
        record_audit_event(
            db, actor_user_id=user.id, action="asset.parameter.update",
            resource_type="asset", resource_id=asset_id,
            metadata={"endpoint_id": endpoint_id, "parameter_id": row.id},
        )
    return row


def delete_parameter(db: Session, asset_id: int, endpoint_id: int, parameter_id: int, user: User) -> None:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)
    _require_endpoint(db, asset_id, endpoint_id)

    row = repo.get(db, endpoint_id, parameter_id)
    if not row:
        raise HTTPException(status_code=404, detail="Parameter not found")

    repo.delete(db, row)
    record_audit_event(
        db, actor_user_id=user.id, action="asset.parameter.delete",
        resource_type="asset", resource_id=asset_id,
        metadata={"endpoint_id": endpoint_id, "parameter_id": parameter_id},
    )
