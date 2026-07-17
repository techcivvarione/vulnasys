from typing import List
from pydantic import BaseModel


class RiskFactorOut(BaseModel):
    factor: str
    points: int
    detail: str


class AssetRiskScoreOut(BaseModel):
    """Deterministic, formula-based -- explicitly NOT AI. See
    app/services/assets/risk_service.py for the full weighting table."""

    score: int
    factors: List[RiskFactorOut]
