"""Deterministic Risk Score endpoint -- explicitly NOT AI. See
app/services/assets/risk_service.py for the full weighting table."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.auth.deps import get_current_user

from app.api.schemas.assets.risk import AssetRiskScoreOut
from app.services.assets import access, risk_service

router = APIRouter(prefix="/assets/{asset_id}/risk-score", tags=["asset-risk"])


@router.get("/", response_model=AssetRiskScoreOut)
def get_risk_score(
    asset_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)
    score, factors = risk_service.calculate_risk_score(db, asset)
    return {"score": score, "factors": factors}
