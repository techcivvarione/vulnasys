from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, field_validator


# -----------------------------
# Client
# -----------------------------
class ClientCreate(BaseModel):
    name: str
    industry: Optional[str] = None
    status: Optional[str] = "Active"
    account_owner_id: Optional[int] = None

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must not be blank")
        return v


class ClientUpdate(BaseModel):
    name: Optional[str] = None
    industry: Optional[str] = None
    status: Optional[str] = None
    account_owner_id: Optional[int] = None

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.strip():
            raise ValueError("name must not be blank")
        return v.strip() if v is not None else v


class ClientOut(BaseModel):
    id: int
    name: str
    industry: Optional[str]
    status: str
    account_owner_id: Optional[int]
    account_owner_username: Optional[str] = None
    created_by: int
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None
    tags: List[str] = []
    contact_count: int = 0
    note_count: int = 0

    class Config:
        from_attributes = True


# -----------------------------
# Client Contact
# -----------------------------
class ClientContactCreate(BaseModel):
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    role_type: Optional[str] = None

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must not be blank")
        return v


class ClientContactUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    role_type: Optional[str] = None


class ClientContactOut(BaseModel):
    id: int
    client_id: int
    name: str
    email: Optional[str]
    phone: Optional[str]
    role_type: Optional[str]
    created_by: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# -----------------------------
# Client Note
# -----------------------------
class ClientNoteCreate(BaseModel):
    body: str

    @field_validator("body")
    @classmethod
    def body_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("body must not be blank")
        return v


class ClientNoteUpdate(BaseModel):
    body: str

    @field_validator("body")
    @classmethod
    def body_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("body must not be blank")
        return v


class ClientNoteOut(BaseModel):
    id: int
    client_id: int
    body: str
    created_by: int
    created_by_username: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# -----------------------------
# Client Tag
# -----------------------------
class ClientTagCreate(BaseModel):
    tag: str

    @field_validator("tag")
    @classmethod
    def tag_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("tag must not be blank")
        return v


class ClientTagOut(BaseModel):
    id: int
    client_id: int
    tag: str
    created_at: datetime

    class Config:
        from_attributes = True


# -----------------------------
# Activity Timeline
# -----------------------------
class ClientActivityOut(BaseModel):
    id: int
    action: str
    actor_user_id: Optional[int]
    actor_username: Optional[str] = None
    resource_type: Optional[str]
    event_metadata: Optional[dict] = None
    created_at: datetime

    class Config:
        from_attributes = True


# -----------------------------
# Linked Projects (read-only, cross-module by client_name match)
# -----------------------------
class ClientProjectOut(BaseModel):
    id: int
    name: str
    status: str
    environment: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None


# -----------------------------
# Dashboard statistics
# -----------------------------
class ClientStatsOut(BaseModel):
    total_clients: int
    by_status: dict
    by_industry: List[dict]
    added_last_30_days: int
