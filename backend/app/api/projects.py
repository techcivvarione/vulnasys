"""
Module 3 -- Projects (Engagements). Thin HTTP router: request parsing,
dependency wiring (auth/CSRF), and delegating to app/services/project_service.py
for every business rule. See that module's docstring for the full scope
decision record (what's built vs. deliberately deferred from the PRD).

The original POST/GET /projects/ endpoints (Phase 1/Module 1) keep their
exact existing request/response contract -- every new field on both is
optional/additive, so an old caller sending the old payload shape still
gets a 200 with the fields it already knew about, unchanged.
"""
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.auth.deps import get_current_user
from app.deps.auth import require_role
from app.core.csrf import verify_csrf

from app.api.schemas.project import (
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
    ProjectScopeUpdate,
    ProjectScopeOut,
    ProjectScopeExceptionCreate,
    ProjectScopeExceptionOut,
    ProjectTeamMemberCreate,
    ProjectTeamMemberUpdate,
    ProjectTeamMemberOut,
    ProjectMilestoneCreate,
    ProjectMilestoneUpdate,
    ProjectMilestoneOut,
    ProjectChecklistItemCreate,
    ProjectChecklistItemUpdate,
    ProjectChecklistItemOut,
    ProjectChecklistCoverageOut,
    ProjectCommentCreate,
    ProjectCommentUpdate,
    ProjectCommentOut,
    ProjectClosureReadinessOut,
    ProjectClosureSummaryOut,
    ProjectSignoffCreate,
)

from app.services import project_service as svc

router = APIRouter(prefix="/projects", tags=["projects"])

FULL_ACCESS_ROLES = svc.FULL_ACCESS_ROLES


# ============================================================================
# CREATE (existing contract, unchanged -- Admin/Team Lead previously;
# Project Manager added to match this module's PRD text, "Admin, Team
# Lead, PM (full)", the same additive-permission pattern used for Clients)
# ============================================================================
@router.post("/", response_model=ProjectOut)
def create_project(
    payload: ProjectCreate,
    user: User = Depends(require_role(*FULL_ACCESS_ROLES)),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    return svc.create_project(db, payload, user)


# ============================================================================
# LIST (existing contract, extended: search/filter/sort + real Analyst
# team-scoping instead of an unconditional empty list)
# ============================================================================
@router.get("/", response_model=list[ProjectOut])
def list_projects(
    response: Response,
    search: str | None = Query(None, description="Matches project name or client name"),
    status: str | None = Query(None),
    engagement_type: str | None = Query(None),
    client_id: int | None = Query(None),
    team_lead: str | None = Query(None),
    include_deleted: bool = Query(False),
    sort_by: str = Query("created_at", pattern="^(name|status|client_name|start_date|end_date|created_at|updated_at)$"),
    sort_dir: str = Query("desc", pattern="^(asc|desc)$"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = svc.list_projects(
        db, user,
        search=search, status=status, engagement_type=engagement_type,
        client_id=client_id, team_lead=team_lead, include_deleted=include_deleted,
        sort_by=sort_by, sort_dir=sort_dir, limit=limit, offset=offset,
    )
    response.headers["X-Total-Count"] = str(total)
    return items


# ============================================================================
# DETAIL / UPDATE / ARCHIVE / RESTORE
# ============================================================================
@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.get_project(db, project_id, user)


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    return svc.update_project(db, project_id, payload, user)


@router.post("/{project_id}/archive", response_model=ProjectOut)
def archive_project(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.archive_project(db, project_id, user)


@router.post("/{project_id}/restore", response_model=ProjectOut)
def restore_project(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.restore_project(db, project_id, user)


# ============================================================================
# SCOPE & RULES OF ENGAGEMENT
# ============================================================================
@router.get("/{project_id}/scope", response_model=ProjectScopeOut)
def get_scope(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.get_scope(db, project_id, user)


@router.patch("/{project_id}/scope", response_model=ProjectScopeOut)
def update_scope(project_id: int, payload: ProjectScopeUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.update_scope(db, project_id, payload, user)


@router.post("/{project_id}/scope/lock", response_model=ProjectScopeOut)
def lock_scope(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.lock_scope(db, project_id, user)


@router.post("/{project_id}/scope/unlock", response_model=ProjectScopeOut)
def unlock_scope(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.unlock_scope(db, project_id, user)


@router.post("/{project_id}/scope/exceptions", response_model=ProjectScopeExceptionOut)
def add_scope_exception(project_id: int, payload: ProjectScopeExceptionCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.add_scope_exception(db, project_id, payload, user)


@router.delete("/{project_id}/scope/exceptions/{exception_id}", status_code=204)
def remove_scope_exception(project_id: int, exception_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    svc.remove_scope_exception(db, project_id, exception_id, user)
    return None


# ============================================================================
# TEAM & ASSIGNMENTS
# ============================================================================
@router.get("/{project_id}/team", response_model=list[ProjectTeamMemberOut])
def list_team(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.list_team(db, project_id, user)


@router.post("/{project_id}/team", response_model=ProjectTeamMemberOut)
def add_team_member(project_id: int, payload: ProjectTeamMemberCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.add_team_member(db, project_id, payload, user)


@router.patch("/{project_id}/team/{member_id}", response_model=ProjectTeamMemberOut)
def update_team_member(project_id: int, member_id: int, payload: ProjectTeamMemberUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.update_team_member(db, project_id, member_id, payload, user)


@router.delete("/{project_id}/team/{member_id}", status_code=204)
def remove_team_member(project_id: int, member_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    svc.remove_team_member(db, project_id, member_id, user)
    return None


# ============================================================================
# MILESTONES / TIMELINE
# ============================================================================
@router.get("/{project_id}/milestones", response_model=list[ProjectMilestoneOut])
def list_milestones(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.list_milestones(db, project_id, user)


@router.post("/{project_id}/milestones", response_model=ProjectMilestoneOut)
def create_milestone(project_id: int, payload: ProjectMilestoneCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.create_milestone(db, project_id, payload, user)


@router.patch("/{project_id}/milestones/{milestone_id}", response_model=ProjectMilestoneOut)
def update_milestone(project_id: int, milestone_id: int, payload: ProjectMilestoneUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.update_milestone(db, project_id, milestone_id, payload, user)


@router.delete("/{project_id}/milestones/{milestone_id}", status_code=204)
def delete_milestone(project_id: int, milestone_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    svc.delete_milestone(db, project_id, milestone_id, user)
    return None


# ============================================================================
# METHODOLOGY CHECKLIST
# ============================================================================
@router.get("/{project_id}/checklist", response_model=list[ProjectChecklistItemOut])
def list_checklist(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.list_checklist(db, project_id, user)


@router.get("/{project_id}/checklist/coverage", response_model=ProjectChecklistCoverageOut)
def checklist_coverage(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.checklist_coverage(db, project_id, user)


@router.post("/{project_id}/checklist", response_model=ProjectChecklistItemOut)
def create_checklist_item(project_id: int, payload: ProjectChecklistItemCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.create_checklist_item(db, project_id, payload, user)


@router.patch("/{project_id}/checklist/{item_id}", response_model=ProjectChecklistItemOut)
def update_checklist_item(project_id: int, item_id: int, payload: ProjectChecklistItemUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.update_checklist_item(db, project_id, item_id, payload, user)


@router.delete("/{project_id}/checklist/{item_id}", status_code=204)
def delete_checklist_item(project_id: int, item_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    svc.delete_checklist_item(db, project_id, item_id, user)
    return None


# ============================================================================
# COMMENTS / COLLABORATION
# ============================================================================
@router.get("/{project_id}/comments", response_model=list[ProjectCommentOut])
def list_comments(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.list_comments(db, project_id, user)


@router.post("/{project_id}/comments", response_model=ProjectCommentOut)
def create_comment(project_id: int, payload: ProjectCommentCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.create_comment(db, project_id, payload, user)


@router.patch("/{project_id}/comments/{comment_id}", response_model=ProjectCommentOut)
def update_comment(project_id: int, comment_id: int, payload: ProjectCommentUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.update_comment(db, project_id, comment_id, payload, user)


@router.post("/{project_id}/comments/{comment_id}/resolve", response_model=ProjectCommentOut)
def resolve_comment(project_id: int, comment_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.resolve_comment(db, project_id, comment_id, user, resolved=True)


@router.post("/{project_id}/comments/{comment_id}/unresolve", response_model=ProjectCommentOut)
def unresolve_comment(project_id: int, comment_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.resolve_comment(db, project_id, comment_id, user, resolved=False)


@router.delete("/{project_id}/comments/{comment_id}", status_code=204)
def delete_comment(project_id: int, comment_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    svc.delete_comment(db, project_id, comment_id, user)
    return None


# ============================================================================
# CLOSURE / ARCHIVAL
# ============================================================================
@router.get("/{project_id}/closure/readiness", response_model=ProjectClosureReadinessOut)
def closure_readiness(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.closure_readiness(db, project_id, user)


@router.get("/{project_id}/closure/summary", response_model=ProjectClosureSummaryOut)
def closure_summary(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.closure_summary(db, project_id, user)


@router.post("/{project_id}/close", response_model=ProjectOut)
def close_project(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.close_project(db, project_id, user)


@router.post("/{project_id}/reopen", response_model=ProjectOut)
def reopen_project(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.reopen_project(db, project_id, user)


@router.post("/{project_id}/signoff", response_model=ProjectOut)
def record_signoff(project_id: int, payload: ProjectSignoffCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db), _csrf=Depends(verify_csrf)):
    return svc.record_signoff(db, project_id, payload, user)
