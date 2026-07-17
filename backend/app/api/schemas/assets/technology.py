from datetime import datetime
from typing import Optional
from pydantic import BaseModel, field_validator


class AssetTechnologyCreate(BaseModel):
    name: str
    version: Optional[str] = None
    vendor: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("name")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must not be blank")
        return v


class AssetTechnologyUpdate(BaseModel):
    name: Optional[str] = None
    version: Optional[str] = None
    vendor: Optional[str] = None
    notes: Optional[str] = None


class AssetTechnologyOut(BaseModel):
    id: int
    asset_id: int
    name: str
    version: Optional[str]
    vendor: Optional[str]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
