"""
Core Asset CRUD. `create_asset` and `list_assets` are the exact same
business logic that used to live directly in app/api/assets.py -- moved
here unchanged (down to the auto-assign-creator-as-AssetUser behavior) so
the POST/GET /assets/ contract and behavior are byte-for-byte identical to
before this module. Everything below the "Module 4" marker is new.
"""
from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.asset import Asset, ALLOWED_ASSET_CRITICALITY, ALLOWED_ASSET_STATUSES
from app.models.asset_user import AssetUser
from app.models.project import Project
from app.models.user import User
from app.core.audit import record_audit_event

from app.repositories.assets import core_repository as repo
from app.services.assets import access

FULL_ACCESS_ROLES = access.FULL_ACCESS_ROLES


def create_asset(db: Session, payload, user: User) -> Asset:
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    asset = Asset(
        project_id=payload.project_id,
        name=payload.name,
        asset_type=payload.asset_type,
        identifier=payload.identifier,
        description=payload.description,
        environment=payload.environment,
        version=payload.version,
        authentication_required=payload.authentication_required,
        in_scope=payload.in_scope,
        notes=payload.notes,
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)

    # Auto-assign creator (unchanged from Phase 1 behavior)
    db.add(AssetUser(asset_id=asset.id, user_id=user.id))
    db.commit()

    record_audit_event(
        db, actor_user_id=user.id, action="asset.create",
        resource_type="asset", resource_id=asset.id,
        metadata={"project_id": asset.project_id},
    )
    return asset


def list_assets(db: Session, user: User, *, project_id: int | None, limit: int, offset: int):
    if user.role.name in FULL_ACCESS_ROLES:
        query = db.query(Asset)
    else:
        query = (
            db.query(Asset)
            .join(AssetUser, Asset.id == AssetUser.asset_id)
            .filter(AssetUser.user_id == user.id)
        )

    if project_id is not None:
        query = query.filter(Asset.project_id == project_id)

    total = query.count()
    items = query.order_by(Asset.id.desc()).offset(offset).limit(limit).all()
    return items, total


# ============================================================================
# Module 4 additions
# ============================================================================
def get_asset(db: Session, asset_id: int, user: User) -> Asset:
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)
    return asset


def update_asset(db: Session, asset_id: int, payload, user: User) -> Asset:
    access.require_full_access(user)
    asset = access.require_asset_or_404(db, asset_id)

    fields = payload.model_dump(exclude_unset=True)
    if "business_criticality" in fields and fields["business_criticality"] is not None:
        if fields["business_criticality"] not in ALLOWED_ASSET_CRITICALITY:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid business_criticality. Allowed: {', '.join(sorted(ALLOWED_ASSET_CRITICALITY))}",
            )
    if "status" in fields and fields["status"] is not None:
        if fields["status"] not in ALLOWED_ASSET_STATUSES:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status. Allowed: {', '.join(sorted(ALLOWED_ASSET_STATUSES))}",
            )
    if "owner_id" in fields and fields["owner_id"] is not None:
        if not db.query(User).filter(User.id == fields["owner_id"]).first():
            raise HTTPException(status_code=400, detail="owner_id does not reference an existing user")

    asset = repo.update_fields(db, asset, fields)

    if fields:
        record_audit_event(
            db, actor_user_id=user.id, action="asset.update",
            resource_type="asset", resource_id=asset.id, metadata=fields,
        )
    return asset
