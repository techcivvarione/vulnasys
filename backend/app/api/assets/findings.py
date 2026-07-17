"""
Honest placeholder for the Findings tab. Module 4's instructions are
explicit: "Do NOT build Findings... prepare clean integration points
only." A real, working Finding model/router already exists in this
codebase from an earlier phase (app/api/findings.py, GET
/findings/?asset_id=X) -- deliberately NOT queried here. Returning real
counts from that table would contradict "Do NOT build Findings" for this
module, and returning a fake `0` would contradict "No dummy data" /
"No placeholder UI". So this endpoint returns an honest
not-yet-integrated shape instead of either.

When Findings integration is greenlit for Assets, this file is the single
place to wire it up -- swap the body of get_findings_placeholder for a
real query against app.models.finding.Finding.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.auth.deps import get_current_user

from app.services.assets import access

router = APIRouter(prefix="/assets/{asset_id}/findings", tags=["asset-findings"])


@router.get("/")
def get_findings_placeholder(
    asset_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)
    return {
        "available": False,
        "count": None,
        "items": [],
        "message": "Findings integration for the Asset workspace is not yet built (Module 4 scope).",
    }
