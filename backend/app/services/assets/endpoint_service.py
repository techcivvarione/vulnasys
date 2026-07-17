"""Business logic for the Endpoints tab: search / filtering / pagination
per the module spec, plus parameters_count hydration for the list view."""
from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.asset_endpoint import AssetEndpoint, ALLOWED_HTTP_METHODS, ALLOWED_ENDPOINT_STATUSES
from app.models.user import User
from app.core.audit import record_audit_event
from app.repositories.assets import endpoint_repository as repo
from app.services.assets import access


def _validate_method(method: str) -> None:
    if method.upper() not in ALLOWED_HTTP_METHODS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid method. Allowed: {', '.join(sorted(ALLOWED_HTTP_METHODS))}",
        )


def _validate_status(status: str) -> None:
    if status not in ALLOWED_ENDPOINT_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Allowed: {', '.join(sorted(ALLOWED_ENDPOINT_STATUSES))}",
        )


def _hydrate_counts(db: Session, asset_id: int, items: list[AssetEndpoint]) -> list[dict]:
    counts = repo.batch_parameter_counts(db, [e.id for e in items])
    out = []
    for e in items:
        row = {
            "id": e.id, "asset_id": e.asset_id, "url": e.url, "method": e.method,
            "auth_required": e.auth_required, "notes": e.notes, "tags": e.tags,
            "status": e.status, "created_at": e.created_at, "updated_at": e.updated_at,
            "parameters_count": counts.get(e.id, 0),
        }
        out.append(row)
    return out


def list_endpoints(
    db: Session, asset_id: int, user: User, *,
    search: str | None = None, status: str | None = None, limit: int = 50, offset: int = 0,
):
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)
    items, total = repo.list_for_asset(db, asset_id, search=search, status=status, limit=limit, offset=offset)
    return _hydrate_counts(db, asset_id, items), total


def create_endpoint(db: Session, asset_id: int, payload, user: User) -> AssetEndpoint:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)
    method = (payload.method or "GET").upper()
    _validate_method(method)
    status = payload.status or "Untested"
    _validate_status(status)

    row = repo.create(
        db, asset_id=asset_id, url=payload.url, method=method,
        auth_required=payload.auth_required or False, notes=payload.notes,
        tags=payload.tags, status=status, created_by=user.id,
    )
    record_audit_event(
        db, actor_user_id=user.id, action="asset.endpoint.create",
        resource_type="asset", resource_id=asset_id, metadata={"endpoint_id": row.id, "url": row.url},
    )
    return row


def update_endpoint(db: Session, asset_id: int, endpoint_id: int, payload, user: User) -> AssetEndpoint:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)

    row = repo.get(db, asset_id, endpoint_id)
    if not row:
        raise HTTPException(status_code=404, detail="Endpoint not found")

    fields = payload.model_dump(exclude_unset=True)
    if "method" in fields and fields["method"] is not None:
        fields["method"] = fields["method"].upper()
        _validate_method(fields["method"])
    if "status" in fields and fields["status"] is not None:
        _validate_status(fields["status"])

    row = repo.update(db, row, fields)

    if fields:
        record_audit_event(
            db, actor_user_id=user.id, action="asset.endpoint.update",
            resource_type="asset", resource_id=asset_id, metadata={"endpoint_id": row.id},
        )
    return row


def delete_endpoint(db: Session, asset_id: int, endpoint_id: int, user: User) -> None:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)

    row = repo.get(db, asset_id, endpoint_id)
    if not row:
        raise HTTPException(status_code=404, detail="Endpoint not found")

    repo.delete(db, row)
    record_audit_event(
        db, actor_user_id=user.id, action="asset.endpoint.delete",
        resource_type="asset", resource_id=asset_id, metadata={"endpoint_id": endpoint_id},
    )
