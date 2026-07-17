from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class AssetScreenshotUpdate(BaseModel):
    caption: Optional[str] = None
    tags: Optional[List[str]] = None


class AssetScreenshotOut(BaseModel):
    id: int
    asset_id: int
    original_filename: str
    caption: Optional[str]
    tags: Optional[List[str]]
    uploaded_by: int
    uploaded_by_username: Optional[str] = None
    created_at: datetime
    deleted_at: Optional[datetime] = None

    class Config:
        from_attributes = True
