from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, field_validator


class AssetEvidenceCreate(BaseModel):
    """For text-based evidence types (http_request, http_response,
    burp_request, burp_response, nmap_output, command_output, log) only.
    File-based types (file, image) are created via the multipart upload
    endpoint instead -- see app/api/assets/evidence.py."""

    evidence_type: str
    title: str
    description: Optional[str] = None
    content: str
    tags: Optional[List[str]] = None

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("title must not be blank")
        return v

    @field_validator("content")
    @classmethod
    def content_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("content must not be blank")
        return v


class AssetEvidenceUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None


class AssetEvidenceOut(BaseModel):
    id: int
    asset_id: int
    evidence_type: str
    title: str
    description: Optional[str]
    content: Optional[str]
    has_file: bool = False
    original_filename: Optional[str]
    tags: Optional[List[str]]
    created_by: int
    created_by_username: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
