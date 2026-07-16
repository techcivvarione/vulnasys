from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.finding import Finding
from app.models.asset import Asset
from app.models.asset_user import AssetUser
from app.models.user import User

from app.api.schemas.finding import FindingCreate, FindingOut
from app.api.schemas.finding_update import FindingUpdate

from app.auth.deps import get_current_user
from app.deps.auth import require_role
from app.core.constants import ALLOWED_SEVERITIES
from app.core.audit import record_audit_event
from app.core.csrf import verify_csrf

router = APIRouter(prefix="/findings", tags=["findings"])


# -----------------------------
# CREATE FINDING
# -----------------------------
@router.post("/", response_model=FindingOut)
def create_finding(
    payload: FindingCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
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

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="finding.create",
        resource_type="finding",
        resource_id=finding.id,
        metadata={"asset_id": finding.asset_id, "severity": finding.severity},
    )

    return finding


# -----------------------------
# LIST FINDINGS
# -----------------------------
@router.get("/", response_model=list[FindingOut])
def list_findings(
    response: Response,
    asset_id: int | None = Query(None, description="Filter to a single asset"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Base visibility: Admin/Team Lead see everything, everyone else only
    # sees findings on assets they're explicitly assigned to.
    if user.role.name in ["Admin", "Team Lead"]:
        query = db.query(Finding)
    else:
        query = (
            db.query(Finding)
            .join(Asset, Finding.asset_id == Asset.id)
            .join(AssetUser, Asset.id == AssetUser.asset_id)
            .filter(AssetUser.user_id == user.id)
        )

    # Fix (audit Section 2.5 / 3.2): the frontend has always sent
    # ?asset_id=... expecting the result to be scoped to that asset. This
    # parameter was previously accepted and silently ignored, causing
    # findings from every asset the user can see to be returned regardless
    # of which asset's page they were viewing -- a cross-asset data leak.
    if asset_id is not None:
        query = query.filter(Finding.asset_id == asset_id)

    total = query.count()
    response.headers["X-Total-Count"] = str(total)

    return (
        query.order_by(Finding.created_at.desc())
        .offset(offset)
        .limit(limit)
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
    _csrf=Depends(verify_csrf),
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

    changes = {}

    # STATUS UPDATE (only if provided)
    if payload.status is not None:
        if payload.status not in allowed_statuses:
            raise HTTPException(
                status_code=400,
                detail="Invalid status value",
            )
        changes["status"] = payload.status
        finding.status = payload.status

    # CWE UPDATE -- now a real, persisted column (see models/finding.py)
    if payload.cwe_id is not None:
        changes["cwe_id"] = payload.cwe_id
        finding.cwe_id = payload.cwe_id

    # OWASP UPDATE -- now a real, persisted column
    if payload.owasp_category is not None:
        changes["owasp_category"] = payload.owasp_category
        finding.owasp_category = payload.owasp_category

    db.commit()
    db.refresh(finding)

    if changes:
        record_audit_event(
            db,
            actor_user_id=user.id,
            action="finding.update",
            resource_type="finding",
            resource_id=finding.id,
            metadata=changes,
        )

    return finding
