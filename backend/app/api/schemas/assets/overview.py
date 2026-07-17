from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class AssetUpdate(BaseModel):
    """Module 4 additions to the existing Asset -- name/identifier/etc.
    stay on the original AssetCreate/AssetOut contract (app/api/schemas/asset.py,
    untouched); this covers only the new fields plus the pre-existing
    optional metadata, for the Overview tab's edit form."""

    name: Optional[str] = None
    identifier: Optional[str] = None
    description: Optional[str] = None
    environment: Optional[str] = None
    version: Optional[str] = None
    authentication_required: Optional[bool] = None
    in_scope: Optional[bool] = None
    notes: Optional[str] = None
    business_criticality: Optional[str] = None
    owner_id: Optional[int] = None
    status: Optional[str] = None


class AssetOverviewOut(BaseModel):
    id: int
    name: str
    identifier: str
    environment: Optional[str]
    business_criticality: str
    owner_id: Optional[int]
    owner_username: Optional[str] = None
    status: str
    in_scope: bool

    risk_score: int
    # Real Findings integration is explicitly deferred for this module (see
    # app/services/assets/risk_service.py docstring) -- None, not 0, so the
    # UI can render an honest "not yet available" state instead of a
    # misleading "zero findings" count.
    open_findings_count: Optional[int] = None

    evidence_count: int
    technology_count: int
    service_count: int
    endpoint_count: int
    screenshot_count: int

    recent_activity: List[dict] = []

    class Config:
        from_attributes = True
