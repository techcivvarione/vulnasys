from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class AssetServiceCreate(BaseModel):
    service_type: str
    port: Optional[int] = None
    protocol: Optional[str] = None
    state: Optional[str] = "open"
    banner: Optional[str] = None
    version: Optional[str] = None
    notes: Optional[str] = None


class AssetServiceUpdate(BaseModel):
    service_type: Optional[str] = None
    port: Optional[int] = None
    protocol: Optional[str] = None
    state: Optional[str] = None
    banner: Optional[str] = None
    version: Optional[str] = None
    notes: Optional[str] = None


class AssetServiceOut(BaseModel):
    id: int
    asset_id: int
    service_type: str
    port: Optional[int]
    protocol: Optional[str]
    state: str
    banner: Optional[str]
    version: Optional[str]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
