from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.auth.deps import get_current_user
from app.core.csrf import verify_csrf

from app.api.schemas.assets.service import (
    AssetServiceCreate, AssetServiceUpdate, AssetServiceOut,
)
from app.services.assets import service_catalog_service as svc

router = APIRouter(prefix="/assets/{asset_id}/services", tags=["asset-services"])


@router.get("/", response_model=list[AssetServiceOut])
def list_services(
    asset_id: int,
    state: str | None = Query(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.list_services(db, asset_id, user, state=state)


@router.post("/", response_model=AssetServiceOut)
def create_service(
    asset_id: int,
    payload: AssetServiceCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    return svc.create_service(db, asset_id, payload, user)


@router.patch("/{service_id}", response_model=AssetServiceOut)
def update_service(
    asset_id: int,
    service_id: int,
    payload: AssetServiceUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    return svc.update_service(db, asset_id, service_id, payload, user)


@router.delete("/{service_id}", status_code=204)
def delete_service(
    asset_id: int,
    service_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    svc.delete_service(db, asset_id, service_id, user)
