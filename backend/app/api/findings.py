from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.finding import Finding
from app.models.asset import Asset
from app.models.asset_user import AssetUser
from app.models.user import User

from app.api.schemas.finding import FindingCreate, FindingOut
from app.api.schemas.finding_update import FindingUpdate

from app.auth.deps import get_current_user
from app.deps.auth import require_role
from app.core.constants import ALLOWED_SEVERITIES

router = APIRouter(prefix="/findings", tags=["findings"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# -----------------------------
# CREATE FINDING
# -----------------------------
@router.post("/", response_model=FindingOut)
def create_finding(
    payload: FindingCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    asset = db.query(Asset).filter(Asset.id == payload.asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    # Asset-level ownership check
    if user.role.name not in ["Admin", "Team Lead"]:
        assigned = (
            db.query(AssetUser)
            .filter(
                AssetUser.asset_id == payload.asset_id,
                AssetUser.user_id == user.id,
            )
            .first()
        )
        if not assigned:
            raise HTTPException(status_code=403, detail="Not assigned to asset")

    # Severity validation
    if payload.severity not in ALLOWED_SEVERITIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid severity. Allowed: {', '.join(ALLOWED_SEVERITIES)}",
        )

    finding = Finding(
        asset_id=payload.asset_id,
        title=payload.title,
        severity=payload.severity,
        description=payload.description,
        impact=payload.impact,
        evidence=payload.evidence,
        created_by=user.id,
    )

    db.add(finding)
    db.commit()
    db.refresh(finding)

    return finding


# -----------------------------
# LIST FINDINGS
# -----------------------------
@router.get("/", response_model=list[FindingOut])
def list_findings(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Admin / Team Lead see all
    if user.role.name in ["Admin", "Team Lead"]:
        return db.query(Finding).all()

    # Analysts see findings only for assets they are assigned to
    return (
        db.query(Finding)
        .join(Asset, Finding.asset_id == Asset.id)
        .join(AssetUser, Asset.id == AssetUser.asset_id)
        .filter(AssetUser.user_id == user.id)
        .all()
    )


# -----------------------------
# UPDATE FINDING (STATUS / CWE / OWASP)
# -----------------------------
@router.patch("/{finding_id}", response_model=FindingOut)
def update_finding(
    finding_id: int,
    payload: FindingUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    finding = db.query(Finding).filter(Finding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    # Authorization check
    if user.role.name not in ["Admin", "Team Lead"]:
        assigned = (
            db.query(AssetUser)
            .filter(
                AssetUser.asset_id == finding.asset_id,
                AssetUser.user_id == user.id,
            )
            .first()
        )
        if not assigned:
            raise HTTPException(status_code=403, detail="Not authorized")

    # Allowed statuses
    allowed_statuses = {
        "Open",
        "Fixed",
        "Retest",
        "Accepted Risk",
        "Closed",
    }

    # ✅ STATUS UPDATE (only if provided)
    if payload.status is not None:
        if payload.status not in allowed_statuses:
            raise HTTPException(
                status_code=400,
                detail="Invalid status value",
            )
        finding.status = payload.status

    # ✅ CWE UPDATE
    if payload.cwe_id is not None:
        finding.cwe_id = payload.cwe_id

    # ✅ OWASP UPDATE
    if payload.owasp_category is not None:
        finding.owasp_category = payload.owasp_category

    db.commit()
    db.refresh(finding)

    return finding
