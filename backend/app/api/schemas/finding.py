from datetime import datetime
from pydantic import BaseModel

class FindingCreate(BaseModel):
    asset_id: int
    title: str
    severity: str
    description: str
    impact: str | None = None
    evidence: str | None = None

class FindingOut(BaseModel):
    id: int
    asset_id: int
    title: str
    severity: str
    status: str
    cwe_id: str | None = None
    owasp_category: str | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
