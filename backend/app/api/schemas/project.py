from datetime import date, datetime
from pydantic import BaseModel, field_validator
from typing import Optional, List


# ============================================================================
# Project (existing schema -- ProjectCreate/ProjectOut fields above the
# Module 3 comment line are UNCHANGED from Phase 1/Module 1, preserving the
# POST/GET /projects/ contract exactly. Everything below is additive.)
# ============================================================================
class ProjectCreate(BaseModel):
    name: str
    client_name: str
    environment: str
    start_date: date
    end_date: Optional[date] = None

    # NEW OPTIONAL METADATA
    client_type: Optional[str] = None
    report_type: Optional[str] = None
    engagement_type: Optional[str] = None

    testing_standards: Optional[List[str]] = None
    compliance_context: Optional[List[str]] = None

    team_lead: Optional[str] = None
    project_owner: Optional[str] = None

    # ---- Module 3 additions (all optional) ----
    client_id: Optional[int] = None
    methodology_standard: Optional[str] = None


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

    # ---- Module 3 additions ----
    client_id: Optional[int] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    methodology_standard: Optional[str] = None
    roe_locked: bool = False
    closed_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    # Computed, hydrated by the service layer -- not real DB columns.
    open_findings_count: int = 0
    at_risk: bool = False
    checklist_coverage_pct: float = 0.0
    team_size: int = 0

    class Config:
        from_attributes = True


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    client_name: Optional[str] = None
    client_id: Optional[int] = None
    environment: Optional[str] = None
    status: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    client_type: Optional[str] = None
    report_type: Optional[str] = None
    engagement_type: Optional[str] = None
    testing_standards: Optional[List[str]] = None
    compliance_context: Optional[List[str]] = None
    team_lead: Optional[str] = None
    project_owner: Optional[str] = None
    methodology_standard: Optional[str] = None

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.strip():
            raise ValueError("name must not be blank")
        return v.strip() if v is not None else v


# ============================================================================
# Scope & Rules of Engagement
# ============================================================================
class ProjectScopeUpdate(BaseModel):
    roe_text: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None


class ProjectScopeAssetOut(BaseModel):
    id: int
    name: str
    asset_type: str
    identifier: str
    in_scope: bool

    class Config:
        from_attributes = True


class ProjectScopeExceptionCreate(BaseModel):
    description: str

    @field_validator("description")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("description must not be blank")
        return v


class ProjectScopeExceptionOut(BaseModel):
    id: int
    project_id: int
    description: str
    created_by: int
    created_by_username: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ProjectScopeOut(BaseModel):
    roe_text: Optional[str]
    roe_locked: bool
    emergency_contact_name: Optional[str]
    emergency_contact_phone: Optional[str]
    in_scope_assets: List[ProjectScopeAssetOut]
    out_of_scope_assets: List[ProjectScopeAssetOut]
    exceptions: List[ProjectScopeExceptionOut]


# ============================================================================
# Team & Assignments
# ============================================================================
class ProjectTeamMemberCreate(BaseModel):
    user_id: int
    role_on_project: str


class ProjectTeamMemberUpdate(BaseModel):
    role_on_project: str


class ProjectTeamMemberOut(BaseModel):
    id: int
    project_id: int
    user_id: int
    username: Optional[str] = None
    role_on_project: str
    assigned_assets_count: int = 0
    assigned_findings_count: int = 0
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# Milestones / Timeline
# ============================================================================
class ProjectMilestoneCreate(BaseModel):
    title: str
    phase: str
    due_date: Optional[date] = None
    status: Optional[str] = "Not Started"

    @field_validator("title")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("title must not be blank")
        return v


class ProjectMilestoneUpdate(BaseModel):
    title: Optional[str] = None
    phase: Optional[str] = None
    due_date: Optional[date] = None
    status: Optional[str] = None


class ProjectMilestoneOut(BaseModel):
    id: int
    project_id: int
    title: str
    phase: str
    due_date: Optional[date]
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# Methodology Checklist
# ============================================================================
class ProjectChecklistItemCreate(BaseModel):
    category: str
    item_text: str
    status: Optional[str] = "Not Started"
    notes: Optional[str] = None
    linked_finding_id: Optional[int] = None

    @field_validator("item_text")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("item_text must not be blank")
        return v


class ProjectChecklistItemUpdate(BaseModel):
    category: Optional[str] = None
    item_text: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None
    linked_finding_id: Optional[int] = None


class ProjectChecklistItemOut(BaseModel):
    id: int
    project_id: int
    category: str
    item_text: str
    status: str
    notes: Optional[str]
    linked_finding_id: Optional[int]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProjectChecklistCoverageOut(BaseModel):
    total_items: int
    done_items: int
    coverage_pct: float
    by_category: List[dict]


# ============================================================================
# Comments / Collaboration
# ============================================================================
class ProjectCommentCreate(BaseModel):
    body: str
    parent_comment_id: Optional[int] = None
    is_client_visible: Optional[bool] = False

    @field_validator("body")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("body must not be blank")
        return v


class ProjectCommentUpdate(BaseModel):
    body: str

    @field_validator("body")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("body must not be blank")
        return v


class ProjectCommentOut(BaseModel):
    id: int
    project_id: int
    parent_comment_id: Optional[int]
    body: str
    is_client_visible: bool
    resolved_at: Optional[datetime]
    resolved_by: Optional[int]
    created_by: int
    created_by_username: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# Closure / Archival
# ============================================================================
class ProjectClosureReadinessOut(BaseModel):
    ready: bool
    blockers: List[str]
    open_critical_findings: int
    open_high_findings: int
    checklist_coverage_pct: float
    scope_locked: bool
    client_signoff_captured: bool


class ProjectSignoffCreate(BaseModel):
    note: Optional[str] = None


class ProjectClosureSummaryOut(BaseModel):
    status: str
    closed_at: Optional[datetime]
    findings_by_severity: dict
    checklist_coverage_pct: float
    team_size: int
    milestone_count: int
    duration_days: Optional[int]
