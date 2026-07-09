from datetime import date
from pydantic import BaseModel
from typing import Optional, List

class ProjectCreate(BaseModel):
    name: str
    client_name: str
    environment: str
    start_date: date
    end_date: Optional[date] = None

    # ✅ NEW OPTIONAL METADATA
    client_type: Optional[str] = None
    report_type: Optional[str] = None
    engagement_type: Optional[str] = None

    testing_standards: Optional[List[str]] = None
    compliance_context: Optional[List[str]] = None

    team_lead: Optional[str] = None
    project_owner: Optional[str] = None


class ProjectOut(BaseModel):
    id: int
    name: str
    client_name: str
    environment: str
    status: str

    client_type: Optional[str]
    report_type: Optional[str]
    engagement_type: Optional[str]
    testing_standards: Optional[List[str]]
    compliance_context: Optional[List[str]]
    team_lead: Optional[str]
    project_owner: Optional[str]

    class Config:
        from_attributes = True
