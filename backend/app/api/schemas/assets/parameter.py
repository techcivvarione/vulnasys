from datetime import datetime
from typing import Optional
from pydantic import BaseModel, field_validator


class AssetParameterCreate(BaseModel):
    name: str
    location: str
    param_type: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("name")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must not be blank")
        return v


class AssetParameterUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    param_type: Optional[str] = None
    notes: Optional[str] = None


class AssetParameterOut(BaseModel):
    id: int
    endpoint_id: int
    name: str
    location: str
    param_type: Optional[str]
    notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class AssetParameterWithEndpointOut(AssetParameterOut):
    """Used by the asset-level flat Parameters tab, which spans every
    endpoint on the asset -- includes the parent endpoint's URL so the UI
    doesn't need a second round-trip per row."""

    endpoint_url: Optional[str] = None
