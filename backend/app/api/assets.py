from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.asset import Asset
from app.models.asset_user import AssetUser
from app.models.project import Project
from app.models.user import User
from app.api.schemas.asset import AssetCreate, AssetOut
from app.auth.deps import get_current_user
from app.deps.auth import require_role
from app.core.audit import record_audit_event
from app.core.csrf import verify_csrf

router = APIRouter(prefix="/assets", tags=["assets"])


# CREATE ASSET (Admin, Team Lead)
@router.post("/", response_model=AssetOut)
def create_asset(
    payload: AssetCreate,
    user: User = Depends(require_role("Admin", "Team Lead")),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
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

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="asset.create",
        resource_type="asset",
        resource_id=asset.id,
        metadata={"project_id": asset.project_id},
    )

    return asset


# LIST ASSETS (Assigned only, optionally scoped to a project)
@router.get("/", response_model=list[AssetOut])
def list_assets(
    response: Response,
    project_id: int | None = Query(None, description="Filter to a single project"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role.name in ["Admin", "Team Lead"]:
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
    response.headers["X-Total-Count"] = str(total)

    return query.order_by(Asset.id.desc()).offset(offset).limit(limit).all()
