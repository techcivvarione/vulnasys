from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.auth.deps import get_current_user
from app.core.csrf import verify_csrf

from app.api.schemas.assets.authentication import (
    AssetAuthenticationCreate, AssetAuthenticationUpdate, AssetAuthenticationOut,
)
from app.services.assets import authentication_service as svc

router = APIRouter(prefix="/assets/{asset_id}/authentication", tags=["asset-authentication"])


@router.get("/", response_model=list[AssetAuthenticationOut])
def list_authentication(
    asset_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.list_authentication(db, asset_id, user)


@router.post("/", response_model=AssetAuthenticationOut)
def create_authentication(
    asset_id: int,
    payload: AssetAuthenticationCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    return svc.create_authentication(db, asset_id, payload, user)


@router.patch("/{auth_id}", response_model=AssetAuthenticationOut)
def update_authentication(
    asset_id: int,
    auth_id: int,
    payload: AssetAuthenticationUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    return svc.update_authentication(db, asset_id, auth_id, payload, user)


@router.delete("/{auth_id}", status_code=204)
def delete_authentication(
    asset_id: int,
    auth_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    svc.delete_authentication(db, asset_id, auth_id, user)
