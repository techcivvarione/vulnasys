from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.auth.deps import get_current_user
from app.core.csrf import verify_csrf

from app.api.schemas.assets.technology import (
    AssetTechnologyCreate, AssetTechnologyUpdate, AssetTechnologyOut,
)
from app.services.assets import technology_service as svc

router = APIRouter(prefix="/assets/{asset_id}/technologies", tags=["asset-technologies"])


@router.get("/", response_model=list[AssetTechnologyOut])
def list_technologies(
    asset_id: int,
    search: str | None = Query(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.list_technologies(db, asset_id, user, search=search)


@router.post("/", response_model=AssetTechnologyOut)
def create_technology(
    asset_id: int,
    payload: AssetTechnologyCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    return svc.create_technology(db, asset_id, payload, user)


@router.patch("/{technology_id}", response_model=AssetTechnologyOut)
def update_technology(
    asset_id: int,
    technology_id: int,
    payload: AssetTechnologyUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    return svc.update_technology(db, asset_id, technology_id, payload, user)


@router.delete("/{technology_id}", status_code=204)
def delete_technology(
    asset_id: int,
    technology_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    svc.delete_technology(db, asset_id, technology_id, user)
