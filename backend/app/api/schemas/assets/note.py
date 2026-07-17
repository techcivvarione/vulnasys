from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, field_validator


class AssetNoteCreate(BaseModel):
    body: str
    tags: Optional[List[str]] = None

    @field_validator("body")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("body must not be blank")
        return v


class AssetNoteUpdate(BaseModel):
    body: str
    tags: Optional[List[str]] = None

    @field_validator("body")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("body must not be blank")
        return v


class AssetNoteOut(BaseModel):
    id: int
    asset_id: int
    body: str
    tags: Optional[List[str]]
    mentioned_user_ids: Optional[List[int]]
    mentioned_usernames: Optional[List[str]] = None
    created_by: int
    created_by_username: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None

    class Config:
        from_attributes = True
