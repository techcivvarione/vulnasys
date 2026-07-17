"""Parameters live under an Endpoint, but the module spec also wants a
flat, asset-level Parameters tab -- `list_asset_parameters` below serves
that view (joined with each parameter's parent endpoint URL)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.auth.deps import get_current_user
from app.core.csrf import verify_csrf

from app.api.schemas.assets.parameter import (
    AssetParameterCreate, AssetParameterUpdate, AssetParameterOut, AssetParameterWithEndpointOut,
)
from app.services.assets import parameter_service as svc

router = APIRouter(tags=["asset-parameters"])


@router.get("/assets/{asset_id}/parameters", response_model=list[AssetParameterWithEndpointOut])
def list_asset_parameters(
    asset_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.list_parameters_for_asset(db, asset_id, user)


@router.get("/assets/{asset_id}/endpoints/{endpoint_id}/parameters", response_model=list[AssetParameterOut])
def list_endpoint_parameters(
    asset_id: int,
    endpoint_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.list_parameters_for_endpoint(db, asset_id, endpoint_id, user)


@router.post("/assets/{asset_id}/endpoints/{endpoint_id}/parameters", response_model=AssetParameterOut)
def create_parameter(
    asset_id: int,
    endpoint_id: int,
    payload: AssetParameterCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    return svc.create_parameter(db, asset_id, endpoint_id, payload, user)


@router.patch("/assets/{asset_id}/endpoints/{endpoint_id}/parameters/{parameter_id}", response_model=AssetParameterOut)
def update_parameter(
    asset_id: int,
    endpoint_id: int,
    parameter_id: int,
    payload: AssetParameterUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    return svc.update_parameter(db, asset_id, endpoint_id, parameter_id, payload, user)


@router.delete("/assets/{asset_id}/endpoints/{endpoint_id}/parameters/{parameter_id}", status_code=204)
def delete_parameter(
    asset_id: int,
    endpoint_id: int,
    parameter_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    svc.delete_parameter(db, asset_id, endpoint_id, parameter_id, user)
