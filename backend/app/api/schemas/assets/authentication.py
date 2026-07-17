from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class TestAccountEntry(BaseModel):
    """Metadata only -- no password/secret field exists here or anywhere
    else on this schema, by design."""

    username: str
    role: Optional[str] = None


class AssetAuthenticationCreate(BaseModel):
    login_url: Optional[str] = None
    auth_type: str
    roles: Optional[List[str]] = None
    test_accounts: Optional[List[TestAccountEntry]] = None
    mfa_enabled: Optional[bool] = False
    notes: Optional[str] = None


class AssetAuthenticationUpdate(BaseModel):
    login_url: Optional[str] = None
    auth_type: Optional[str] = None
    roles: Optional[List[str]] = None
    test_accounts: Optional[List[TestAccountEntry]] = None
    mfa_enabled: Optional[bool] = None
    notes: Optional[str] = None


class AssetAuthenticationOut(BaseModel):
    id: int
    asset_id: int
    login_url: Optional[str]
    auth_type: str
    roles: Optional[List[str]]
    test_accounts: Optional[List[TestAccountEntry]]
    mfa_enabled: bool
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
