from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class AssetTimelineEventOut(BaseModel):
    """Derived from the existing audit_log table (resource_type='asset'),
    same convention as Clients' and Projects' Activity Timeline -- no new
    table. This single feed also serves as the Module 4 spec's "Activity"
    tab; see the router module docstring for why the two weren't split
    into separate, identical views."""

    id: int
    action: str
    actor_user_id: Optional[int]
    actor_username: Optional[str] = None
    event_metadata: Optional[dict] = None
    created_at: datetime

    class Config:
        from_attributes = True
