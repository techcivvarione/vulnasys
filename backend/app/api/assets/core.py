"""
Core Asset endpoints. POST/GET /assets/ are preserved byte-for-byte from
the pre-Module-4 app/api/assets.py (down to the `require_role` dependency
directly on the create route, matching the original router-level check
rather than a service-level one, since core_service.create_asset /
list_assets were moved verbatim). GET/PATCH /assets/{id} and the Overview
aggregate are new in Module 4.
"""
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.api.schemas.asset import AssetCreate, AssetOut
from app.api.schemas.assets.overview import AssetUpdate, AssetOverviewOut
from app.auth.deps import get_current_user
from app.deps.auth import require_role
from app.core.csrf import verify_csrf

from app.services.assets import core_service, overview_service
from app.repositories.assets import core_repository

router = APIRouter(prefix="/assets", tags=["assets"])


def _with_owner_usernames(db: Session, assets):
    """Hydrates AssetOut.owner_username via one batched lookup -- never a
    per-row query, same N+1-avoidance convention used everywhere else in
    this codebase (Dashboard, Projects team hydration, etc)."""
    owner_ids = {a.owner_id for a in assets if a.owner_id}
    names = core_repository.batch_usernames(db, owner_ids)
    out = []
    for a in assets:
        item = AssetOut.model_validate(a)
        item.owner_username = names.get(a.owner_id)
        out.append(item)
    return out


@router.post("/", response_model=AssetOut)
def create_asset(
    payload: AssetCreate,
    user: User = Depends(require_role("Admin", "Team Lead")),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    return core_service.create_asset(db, payload, user)


@router.get("/", response_model=list[AssetOut])
def list_assets(
    response: Response,
    project_id: int | None = Query(None, description="Filter to a single project"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = core_service.list_assets(db, user, project_id=project_id, limit=limit, offset=offset)
    response.headers["X-Total-Count"] = str(total)
    return _with_owner_usernames(db, items)


@router.get("/{asset_id}", response_model=AssetOut)
def get_asset(
    asset_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    asset = core_service.get_asset(db, asset_id, user)
    return _with_owner_usernames(db, [asset])[0]


@router.patch("/{asset_id}", response_model=AssetOut)
def update_asset(
    asset_id: int,
    payload: AssetUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    return core_service.update_asset(db, asset_id, payload, user)


@router.get("/{asset_id}/overview", response_model=AssetOverviewOut)
def get_asset_overview(
    asset_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return overview_service.get_overview(db, asset_id, user)
