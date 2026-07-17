from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.auth.deps import get_current_user
from app.core.csrf import verify_csrf

from app.api.schemas.assets.endpoint import (
    AssetEndpointCreate, AssetEndpointUpdate, AssetEndpointOut,
)
from app.services.assets import endpoint_service as svc

router = APIRouter(prefix="/assets/{asset_id}/endpoints", tags=["asset-endpoints"])


@router.get("/", response_model=list[AssetEndpointOut])
def list_endpoints(
    asset_id: int,
    response: Response,
    search: str | None = Query(None),
    status: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = svc.list_endpoints(db, asset_id, user, search=search, status=status, limit=limit, offset=offset)
    response.headers["X-Total-Count"] = str(total)
    return items


@router.post("/", response_model=AssetEndpointOut)
def create_endpoint(
    asset_id: int,
    payload: AssetEndpointCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    return svc.create_endpoint(db, asset_id, payload, user)


@router.patch("/{endpoint_id}", response_model=AssetEndpointOut)
def update_endpoint(
    asset_id: int,
    endpoint_id: int,
    payload: AssetEndpointUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    return svc.update_endpoint(db, asset_id, endpoint_id, payload, user)


@router.delete("/{endpoint_id}", status_code=204)
def delete_endpoint(
    asset_id: int,
    endpoint_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    svc.delete_endpoint(db, asset_id, endpoint_id, user)
