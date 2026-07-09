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

    class Config:
        from_attributes = True
