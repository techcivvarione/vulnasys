from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, field_validator


class AssetEndpointCreate(BaseModel):
    url: str
    method: Optional[str] = "GET"
    auth_required: Optional[bool] = False
    notes: Optional[str] = None
    tags: Optional[List[str]] = None
    status: Optional[str] = "Untested"

    @field_validator("url")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("url must not be blank")
        return v


class AssetEndpointUpdate(BaseModel):
    url: Optional[str] = None
    method: Optional[str] = None
    auth_required: Optional[bool] = None
    notes: Optional[str] = None
    tags: Optional[List[str]] = None
    status: Optional[str] = None


class AssetEndpointOut(BaseModel):
    id: int
    asset_id: int
    url: str
    method: str
    auth_required: bool
    notes: Optional[str]
    tags: Optional[List[str]]
    status: str
    parameters_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
