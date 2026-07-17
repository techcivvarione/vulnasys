from datetime import datetime
from pydantic import BaseModel
from typing import Optional

class AssetCreate(BaseModel):
    project_id: int
    name: str
    asset_type: str
    identifier: str
    description: Optional[str] = None

    # NEW OPTIONAL METADATA (PHASE 2)
    environment: Optional[str] = None
    version: Optional[str] = None
    authentication_required: Optional[bool] = False
    in_scope: Optional[bool] = True
    notes: Optional[str] = None


class AssetOut(BaseModel):
    id: int
    project_id: int
    name: str
    asset_type: str
    identifier: str
    description: Optional[str]

    # NEW OPTIONAL METADATA (PHASE 2)
    environment: Optional[str]
    version: Optional[str]
    authentication_required: bool
    in_scope: bool
    notes: Optional[str]

    # Module 4 additions -- purely additive, so any caller written against
    # the pre-Module-4 contract keeps working unchanged (it just ignores
    # these fields). owner_username is hydrated by the router via a
    # batched lookup (app/repositories/assets/core_repository.py
    # batch_usernames), never a per-row query.
    business_criticality: Optional[str] = None
    owner_id: Optional[int] = None
    owner_username: Optional[str] = None
    status: Optional[str] = None

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
