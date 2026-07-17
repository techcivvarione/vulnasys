"""
Shared access-control helpers for every Module 4 (Assets) service module.

RBAC follows the existing codebase convention EXACTLY, per this module's
explicit "Follow existing RBAC. Do not expand privileges" instruction --
unlike Clients/Projects, Project Manager is deliberately NOT added to the
full-access set here, matching the pre-existing app/api/assets.py and
app/api/findings.py behavior (Admin/Team Lead full access; every other
role scoped to assets they're explicitly assigned to via AssetUser, the
same table Findings already uses).
"""
from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.asset import Asset
from app.models.user import User
from app.repositories.assets import core_repository as repo

FULL_ACCESS_ROLES = ("Admin", "Team Lead")


def is_full_access(user: User) -> bool:
    return user.role.name in FULL_ACCESS_ROLES


def require_full_access(user: User) -> None:
    if not is_full_access(user):
        raise HTTPException(status_code=403, detail="Insufficient permissions")


def require_asset_or_404(db: Session, asset_id: int) -> Asset:
    asset = repo.get_by_id(db, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset


def require_asset_access(db: Session, asset: Asset, user: User) -> None:
    """View/comment access to an asset's workspace: Admin/Team Lead
    always; everyone else only if assigned via AssetUser (identical rule
    to the pre-existing GET /assets/ and GET /findings/ scoping)."""
    if is_full_access(user):
        return
    if repo.is_assigned(db, asset.id, user.id):
        return
    raise HTTPException(status_code=403, detail="Not assigned to this asset")
