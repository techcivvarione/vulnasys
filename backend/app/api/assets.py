from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.asset import Asset
from app.models.asset_user import AssetUser
from app.models.project import Project
from app.models.user import User
from app.api.schemas.asset import AssetCreate, AssetOut
from app.auth.deps import get_current_user
from app.deps.auth import require_role

router = APIRouter(prefix="/assets", tags=["assets"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# CREATE ASSET (Admin, Team Lead)
@router.post("/", response_model=AssetOut)
def create_asset(
    payload: AssetCreate,
    user: User = Depends(require_role("Admin", "Team Lead")),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    asset = Asset(
        project_id=payload.project_id,
        name=payload.name,
        asset_type=payload.asset_type,
        identifier=payload.identifier,
        description=payload.description,

        # NEW OPTIONAL METADATA (PHASE 2)
        environment=payload.environment,
        version=payload.version,
        authentication_required=payload.authentication_required,
        in_scope=payload.in_scope,
        notes=payload.notes,
    )

    db.add(asset)
    db.commit()
    db.refresh(asset)

    # Auto-assign creator
    db.add(AssetUser(asset_id=asset.id, user_id=user.id))
    db.commit()

    return asset


# LIST ASSETS (Assigned only)
@router.get("/", response_model=list[AssetOut])
def list_assets(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role.name in ["Admin", "Team Lead"]:
        return db.query(Asset).all()

    return (
        db.query(Asset)
        .join(AssetUser, Asset.id == AssetUser.asset_id)
        .filter(AssetUser.user_id == user.id)
        .all()
    )
