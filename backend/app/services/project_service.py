"""
Business logic for Module 3 (Projects / Engagements). PRD Section 3,
Module 3.

Scope decisions (grounded in the PRD text, the current real schema, and the
"no placeholder UI / no dummy data / no mock APIs" + "every feature must be
production-ready" rules governing this phase of the build):

Built, for real, against real data:
  - Project List / CRUD, search/filter/sort/pagination, soft delete+restore
    (Closure/Archival page's "Archive" action).
  - Project Overview stats: findings-by-severity (via the existing Asset/
    Finding tables, same join pattern as Dashboard), team size, checklist
    coverage %, an "at risk" flag.
  - Scope & Rules of Engagement: a real ROE text document + lock/unlock,
    emergency contact fields, and an exceptions log. In/out-of-scope asset
    lists reuse the *existing* Asset.in_scope flag (Assets module, read-
    only here) rather than inventing a parallel scope table.
  - Team & Assignments: a real project_team_members table (Lead/Tester/
    Reviewer), with per-member assigned-assets/assigned-findings counts
    computed from the existing AssetUser scoping table.
  - Timeline: implemented as a real, sortable Milestone list (title, phase,
    due date, status) rather than a drag-and-drop Gantt chart with
    dependency lines -- see "Deferred" below.
  - Methodology Checklist: real category/item/status rows with a computed
    coverage %, optionally linked to a real Finding.
  - Comments/Collaboration: real threaded comments (one level of nesting),
    resolve/unresolve, and an `is_client_visible` flag stored now so the
    data model doesn't change when a Client Portal ships later -- there is
    no client-facing surface today, so the flag is purely a badge.
  - Closure/Archival: a real, deterministic readiness gate (blocks closing
    a project that has open Critical/High findings) and a real closure
    summary aggregated from actual data. "Generate closure summary" is
    implemented as real aggregation, not a generated document.

Deliberately deferred (flagged here, not silently dropped):
  - AI features (scope-writer, staffing recommendation, schedule-risk
    prediction, coverage-gap analysis, thread summarization, closure-
    readiness "AI check", at-risk "AI badge"): this codebase has no LLM
    integration anywhere. The one exception is `compute_at_risk` below,
    which is a deterministic heuristic (same pattern as Dashboard's
    `heuristic_risk_score`) -- explicitly labeled non-AI.
  - Visual Gantt chart with drag-to-adjust dates and dependency lines:
    replaced with the Milestone list above. A real Gantt renderer is a
    substantial frontend investment with no backend dependency; the data
    model (milestones with due dates) supports adding one later without
    migration changes.
  - E-signature capture for client sign-off: `client_signoff_at/by` records
    that a sign-off was manually captured by a team member, not a real
    e-signature flow (no e-sign provider integrated anywhere).
  - Client Portal-scoped views ("Client sees a stripped-down version"):
    the Client Portal itself is a separate, unbuilt PRD roadmap item
    (gated behind RBAC Expansion per the PRD's own roadmap ordering) --
    every endpoint here is internal-only.
  - Project Settings' "retest SLA override" / "report template override":
    both reference modules (Retest, Reports) that don't exist yet in this
    codebase. Not built. "Custom fields" (a dynamic field builder) is also
    not built -- no concrete requirement surfaced one, and it's a
    significant feature on its own.
  - Role mapping: the PRD's "Pentester" and "Reviewer" roles don't exist in
    this codebase's real RBAC (Admin, Team Lead, Analyst, Project Manager --
    app/db/bootstrap.py). Analyst is treated as the closest match to
    "Pentester" for permission purposes, consistent with the same mapping
    made in the Clients module. There is no real "Reviewer" role; anywhere
    the PRD grants Reviewer access, Analyst-with-team-membership is used
    instead.
"""
from __future__ import annotations

from datetime import date, datetime

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.project import (
    Project,
    ALLOWED_PROJECT_STATUSES,
    ALLOWED_METHODOLOGY_STANDARDS,
)
from app.models.project_team_member import ProjectTeamMember, ALLOWED_PROJECT_ROLES
from app.models.project_milestone import (
    ALLOWED_MILESTONE_PHASES,
    ALLOWED_MILESTONE_STATUSES,
)
from app.models.project_checklist_item import ALLOWED_CHECKLIST_STATUSES
from app.models.client import Client
from app.models.finding import Finding
from app.models.user import User

from app.api.schemas.project import (
    ProjectOut,
    ProjectScopeAssetOut,
    ProjectScopeExceptionOut,
    ProjectScopeOut,
    ProjectTeamMemberOut,
    ProjectMilestoneOut,
    ProjectChecklistItemOut,
    ProjectChecklistCoverageOut,
    ProjectCommentOut,
    ProjectClosureReadinessOut,
    ProjectClosureSummaryOut,
)

from app.core.audit import record_audit_event
from app.repositories import project_repository as repo

FULL_ACCESS_ROLES = ("Admin", "Team Lead", "Project Manager")

# Matches app/api/dashboard.py's OPEN_STATUSES convention (kept as an
# independent copy rather than importing from an API module into a service
# module -- Dashboard is frozen and this keeps the layers decoupled).
OPEN_FINDING_STATUSES = ["Open", "Retest"]
GATE_SEVERITIES = ("Critical", "High")


# ============================================================================
# Access control helpers
# ============================================================================
def _is_full_access(user: User) -> bool:
    return user.role.name in FULL_ACCESS_ROLES


def require_full_access(user: User) -> None:
    if not _is_full_access(user):
        raise HTTPException(status_code=403, detail="Insufficient permissions")


def require_project_or_404(db: Session, project_id: int) -> Project:
    project = repo.get_by_id(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def require_project_access(db: Session, project: Project, user: User) -> None:
    """View access for a project's workspace pages: Admin/Team Lead/PM
    always; any other role (Analyst) only if explicitly assigned via
    project_team_members. Matches the PRD's Overview permission ("Scoped
    to assigned team + Admin/PM") applied consistently across the whole
    workspace."""
    if _is_full_access(user):
        return
    if repo.is_team_member(db, project.id, user.id):
        return
    raise HTTPException(status_code=403, detail="Not assigned to this project")


def _can_edit_checklist(db: Session, project: Project, user: User) -> bool:
    """PRD: checklist edit = Team Lead (+ Admin/PM baseline) OR an assigned
    Pentester (Analyst on this codebase's real roles)."""
    if _is_full_access(user):
        return True
    if user.role.name == "Analyst" and repo.is_team_member(db, project.id, user.id):
        return True
    return False


# ============================================================================
# Validation helpers
# ============================================================================
def _validate_status(status: str) -> None:
    if status not in ALLOWED_PROJECT_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Allowed: {', '.join(sorted(ALLOWED_PROJECT_STATUSES))}",
        )


def _validate_methodology(standard: str) -> None:
    if standard not in ALLOWED_METHODOLOGY_STANDARDS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid methodology_standard. Allowed: {', '.join(sorted(ALLOWED_METHODOLOGY_STANDARDS))}",
        )


def _validate_team_role(role: str) -> None:
    if role not in ALLOWED_PROJECT_ROLES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid role_on_project. Allowed: {', '.join(sorted(ALLOWED_PROJECT_ROLES))}",
        )


def _validate_milestone_phase(phase: str) -> None:
    if phase not in ALLOWED_MILESTONE_PHASES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid phase. Allowed: {', '.join(sorted(ALLOWED_MILESTONE_PHASES))}",
        )


def _validate_milestone_status(status: str) -> None:
    if status not in ALLOWED_MILESTONE_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Allowed: {', '.join(sorted(ALLOWED_MILESTONE_STATUSES))}",
        )


def _validate_checklist_status(status: str) -> None:
    if status not in ALLOWED_CHECKLIST_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Allowed: {', '.join(sorted(ALLOWED_CHECKLIST_STATUSES))}",
        )


def _sync_client_name(db: Session, fields: dict) -> None:
    """If client_id is present in `fields`, resolve it and overwrite
    client_name so every existing consumer that matches on the legacy
    client_name string (notably Clients module's frozen, read-only
    GET /clients/{id}/projects) keeps working transparently."""
    client_id = fields.get("client_id")
    if client_id is None:
        return
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=400, detail="client_id does not reference an existing client")
    fields["client_name"] = client.name


# ============================================================================
# Deterministic "at risk" heuristic (NOT AI -- see module docstring)
# ============================================================================
def compute_at_risk(project: Project, open_gate_findings: int) -> bool:
    if project.status != "Active" or not project.end_date:
        return False
    days_remaining = (project.end_date - date.today()).days
    if days_remaining < 0:
        return True
    if open_gate_findings > 0 and days_remaining <= 3:
        return True
    return False


# ============================================================================
# Serialization
# ============================================================================
def _serialize_project(
    project: Project,
    *,
    severity_counts: dict[str, int],
    coverage_pct: float,
    team_size: int,
) -> ProjectOut:
    gate_open = sum(severity_counts.get(s, 0) for s in GATE_SEVERITIES)
    out = ProjectOut.model_validate(project)
    out.open_findings_count = sum(severity_counts.values())
    out.at_risk = compute_at_risk(project, gate_open)
    out.checklist_coverage_pct = coverage_pct
    out.team_size = team_size
    return out


def _serialize_projects_batch(db: Session, projects: list[Project]) -> list[ProjectOut]:
    if not projects:
        return []
    ids = [p.id for p in projects]
    severity_by_project = repo.batch_open_findings_by_severity(db, ids, OPEN_FINDING_STATUSES)
    coverage_by_project = repo.batch_checklist_coverage(db, ids)
    team_sizes = repo.batch_team_sizes(db, ids)
    return [
        _serialize_project(
            p,
            severity_counts=severity_by_project.get(p.id, {}),
            coverage_pct=coverage_by_project.get(p.id, 0.0),
            team_size=team_sizes.get(p.id, 0),
        )
        for p in projects
    ]


# ============================================================================
# Project CRUD
# ============================================================================
def create_project(db: Session, payload, user: User) -> ProjectOut:
    fields = payload.model_dump()
    if fields.get("methodology_standard"):
        _validate_methodology(fields["methodology_standard"])
    _sync_client_name(db, fields)
    fields["created_by"] = user.id

    project = repo.create(db, **fields)

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="project.create",
        resource_type="project",
        resource_id=project.id,
        metadata={"name": project.name},
    )

    return _serialize_projects_batch(db, [project])[0]


def list_projects(
    db: Session,
    user: User,
    *,
    search: str | None,
    status: str | None,
    engagement_type: str | None,
    client_id: int | None,
    team_lead: str | None,
    include_deleted: bool,
    sort_by: str,
    sort_dir: str,
    limit: int,
    offset: int,
) -> tuple[list[ProjectOut], int]:
    if status:
        _validate_status(status)

    only_ids = None
    if not _is_full_access(user):
        # PRD: "Pentester/Reviewer (see only assigned projects)". Analyst
        # (this codebase's closest real role) sees only projects they're a
        # project_team_members row on -- a real capability now that team
        # assignment exists, replacing the previous unconditional empty
        # list this endpoint returned for any non-Admin/Team-Lead caller.
        only_ids = repo.project_ids_for_user(db, user.id)

    items, total = repo.list_projects(
        db,
        include_deleted=include_deleted,
        search=search,
        status=status,
        engagement_type=engagement_type,
        client_id=client_id,
        team_lead=team_lead,
        only_project_ids=only_ids,
        sort_by=sort_by,
        sort_dir=sort_dir,
        limit=limit,
        offset=offset,
    )
    return _serialize_projects_batch(db, items), total


def get_project(db: Session, project_id: int, user: User) -> ProjectOut:
    project = require_project_or_404(db, project_id)
    require_project_access(db, project, user)
    return _serialize_projects_batch(db, [project])[0]


def update_project(db: Session, project_id: int, payload, user: User) -> ProjectOut:
    require_full_access(user)
    project = require_project_or_404(db, project_id)

    fields = payload.model_dump(exclude_unset=True)
    if "status" in fields and fields["status"] is not None:
        _validate_status(fields["status"])
    if "methodology_standard" in fields and fields["methodology_standard"] is not None:
        _validate_methodology(fields["methodology_standard"])
    if "client_id" in fields and fields["client_id"] is not None:
        _sync_client_name(db, fields)

    project = repo.update_fields(db, project, fields)

    if fields:
        record_audit_event(
            db,
            actor_user_id=user.id,
            action="project.update",
            resource_type="project",
            resource_id=project.id,
            metadata={k: v for k, v in fields.items() if k != "compliance_context"},
        )

    return _serialize_projects_batch(db, [project])[0]


def archive_project(db: Session, project_id: int, user: User) -> ProjectOut:
    require_full_access(user)
    project = require_project_or_404(db, project_id)
    if project.deleted_at is not None:
        raise HTTPException(status_code=400, detail="Project is already archived")

    project = repo.update_fields(db, project, {"deleted_at": datetime.utcnow()})

    record_audit_event(
        db, actor_user_id=user.id, action="project.archive",
        resource_type="project", resource_id=project.id,
    )
    return _serialize_projects_batch(db, [project])[0]


def restore_project(db: Session, project_id: int, user: User) -> ProjectOut:
    require_full_access(user)
    project = require_project_or_404(db, project_id)
    if project.deleted_at is None:
        raise HTTPException(status_code=400, detail="Project is not archived")

    project = repo.update_fields(db, project, {"deleted_at": None})

    record_audit_event(
        db, actor_user_id=user.id, action="project.restore",
        resource_type="project", resource_id=project.id,
    )
    return _serialize_projects_batch(db, [project])[0]


# ============================================================================
# Scope & Rules of Engagement
# ============================================================================
def get_scope(db: Session, project_id: int, user: User) -> ProjectScopeOut:
    project = require_project_or_404(db, project_id)
    require_project_access(db, project, user)

    assets = repo.assets_for_project(db, project_id)
    in_scope = [ProjectScopeAssetOut.model_validate(a) for a in assets if a.in_scope]
    out_scope = [ProjectScopeAssetOut.model_validate(a) for a in assets if not a.in_scope]

    exceptions = repo.list_scope_exceptions(db, project_id)
    author_ids = {e.created_by for e in exceptions}
    usernames = repo.batch_usernames(db, author_ids)
    exception_rows = []
    for e in exceptions:
        row = ProjectScopeExceptionOut.model_validate(e)
        row.created_by_username = usernames.get(e.created_by)
        exception_rows.append(row)

    return ProjectScopeOut(
        roe_text=project.roe_text,
        roe_locked=project.roe_locked,
        emergency_contact_name=project.emergency_contact_name,
        emergency_contact_phone=project.emergency_contact_phone,
        in_scope_assets=in_scope,
        out_of_scope_assets=out_scope,
        exceptions=exception_rows,
    )


def update_scope(db: Session, project_id: int, payload, user: User) -> ProjectScopeOut:
    require_full_access(user)
    project = require_project_or_404(db, project_id)
    if project.roe_locked:
        raise HTTPException(status_code=400, detail="Scope is locked -- unlock before editing")

    fields = payload.model_dump(exclude_unset=True)
    repo.update_fields(db, project, fields)

    record_audit_event(
        db, actor_user_id=user.id, action="project.scope.update",
        resource_type="project", resource_id=project.id,
    )
    return get_scope(db, project_id, user)


def lock_scope(db: Session, project_id: int, user: User) -> ProjectScopeOut:
    require_full_access(user)
    project = require_project_or_404(db, project_id)
    repo.update_fields(db, project, {"roe_locked": True})
    record_audit_event(
        db, actor_user_id=user.id, action="project.scope.lock",
        resource_type="project", resource_id=project.id,
    )
    return get_scope(db, project_id, user)


def unlock_scope(db: Session, project_id: int, user: User) -> ProjectScopeOut:
    require_full_access(user)
    project = require_project_or_404(db, project_id)
    repo.update_fields(db, project, {"roe_locked": False})
    record_audit_event(
        db, actor_user_id=user.id, action="project.scope.unlock",
        resource_type="project", resource_id=project.id,
    )
    return get_scope(db, project_id, user)


def add_scope_exception(db: Session, project_id: int, payload, user: User) -> ProjectScopeExceptionOut:
    require_full_access(user)
    project = require_project_or_404(db, project_id)

    exc = repo.create_scope_exception(
        db, project_id=project.id, description=payload.description, created_by=user.id,
    )
    record_audit_event(
        db, actor_user_id=user.id, action="project.scope.exception.add",
        resource_type="project", resource_id=project.id, metadata={"exception_id": exc.id},
    )
    out = ProjectScopeExceptionOut.model_validate(exc)
    out.created_by_username = user.username
    return out


def remove_scope_exception(db: Session, project_id: int, exception_id: int, user: User) -> None:
    require_full_access(user)
    require_project_or_404(db, project_id)
    exc = repo.get_scope_exception(db, project_id, exception_id)
    if not exc:
        raise HTTPException(status_code=404, detail="Scope exception not found")
    repo.delete_scope_exception(db, exc)
    record_audit_event(
        db, actor_user_id=user.id, action="project.scope.exception.remove",
        resource_type="project", resource_id=project_id, metadata={"exception_id": exception_id},
    )


# ============================================================================
# Team & Assignments
# ============================================================================
def _serialize_team_member(db: Session, project_id: int, member: ProjectTeamMember, usernames: dict) -> ProjectTeamMemberOut:
    assets_count, findings_count = repo.assigned_counts_for_user_on_project(db, project_id, member.user_id)
    out = ProjectTeamMemberOut.model_validate(member)
    out.username = usernames.get(member.user_id)
    out.assigned_assets_count = assets_count
    out.assigned_findings_count = findings_count
    return out


def list_team(db: Session, project_id: int, user: User) -> list[ProjectTeamMemberOut]:
    project = require_project_or_404(db, project_id)
    require_project_access(db, project, user)

    members = repo.list_team_members(db, project_id)
    usernames = repo.batch_usernames(db, {m.user_id for m in members})
    return [_serialize_team_member(db, project_id, m, usernames) for m in members]


def add_team_member(db: Session, project_id: int, payload, user: User) -> ProjectTeamMemberOut:
    require_full_access(user)
    project = require_project_or_404(db, project_id)
    _validate_team_role(payload.role_on_project)

    if not db.query(User).filter(User.id == payload.user_id).first():
        raise HTTPException(status_code=400, detail="user_id does not reference an existing user")

    try:
        member = repo.add_team_member(
            db,
            project_id=project.id,
            user_id=payload.user_id,
            role_on_project=payload.role_on_project,
            created_by=user.id,
        )
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="This user is already assigned to the project")

    record_audit_event(
        db, actor_user_id=user.id, action="project.team.add",
        resource_type="project", resource_id=project.id,
        metadata={"user_id": payload.user_id, "role_on_project": payload.role_on_project},
    )
    usernames = repo.batch_usernames(db, {member.user_id})
    return _serialize_team_member(db, project_id, member, usernames)


def update_team_member(db: Session, project_id: int, member_id: int, payload, user: User) -> ProjectTeamMemberOut:
    require_full_access(user)
    require_project_or_404(db, project_id)
    _validate_team_role(payload.role_on_project)

    member = repo.get_team_member(db, project_id, member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Team member not found")

    member = repo.update_team_member(db, member, payload.role_on_project)

    record_audit_event(
        db, actor_user_id=user.id, action="project.team.update",
        resource_type="project", resource_id=project_id,
        metadata={"member_id": member.id, "role_on_project": member.role_on_project},
    )
    usernames = repo.batch_usernames(db, {member.user_id})
    return _serialize_team_member(db, project_id, member, usernames)


def remove_team_member(db: Session, project_id: int, member_id: int, user: User) -> None:
    require_full_access(user)
    require_project_or_404(db, project_id)
    member = repo.get_team_member(db, project_id, member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Team member not found")

    repo.delete_team_member(db, member)
    record_audit_event(
        db, actor_user_id=user.id, action="project.team.remove",
        resource_type="project", resource_id=project_id, metadata={"member_id": member_id},
    )


# ============================================================================
# Milestones / Timeline
# ============================================================================
def list_milestones(db: Session, project_id: int, user: User) -> list[ProjectMilestoneOut]:
    project = require_project_or_404(db, project_id)
    require_project_access(db, project, user)
    return [ProjectMilestoneOut.model_validate(m) for m in repo.list_milestones(db, project_id)]


def create_milestone(db: Session, project_id: int, payload, user: User) -> ProjectMilestoneOut:
    require_full_access(user)
    project = require_project_or_404(db, project_id)
    _validate_milestone_phase(payload.phase)
    status = payload.status or "Not Started"
    _validate_milestone_status(status)

    milestone = repo.create_milestone(
        db, project_id=project.id, title=payload.title, phase=payload.phase,
        due_date=payload.due_date, status=status, created_by=user.id,
    )
    record_audit_event(
        db, actor_user_id=user.id, action="project.milestone.create",
        resource_type="project", resource_id=project.id, metadata={"milestone_id": milestone.id},
    )
    return ProjectMilestoneOut.model_validate(milestone)


def update_milestone(db: Session, project_id: int, milestone_id: int, payload, user: User) -> ProjectMilestoneOut:
    require_full_access(user)
    require_project_or_404(db, project_id)
    milestone = repo.get_milestone(db, project_id, milestone_id)
    if not milestone:
        raise HTTPException(status_code=404, detail="Milestone not found")

    fields = payload.model_dump(exclude_unset=True)
    if "phase" in fields and fields["phase"] is not None:
        _validate_milestone_phase(fields["phase"])
    if "status" in fields and fields["status"] is not None:
        _validate_milestone_status(fields["status"])

    milestone = repo.update_milestone(db, milestone, fields)
    record_audit_event(
        db, actor_user_id=user.id, action="project.milestone.update",
        resource_type="project", resource_id=project_id, metadata={"milestone_id": milestone.id},
    )
    return ProjectMilestoneOut.model_validate(milestone)


def delete_milestone(db: Session, project_id: int, milestone_id: int, user: User) -> None:
    require_full_access(user)
    require_project_or_404(db, project_id)
    milestone = repo.get_milestone(db, project_id, milestone_id)
    if not milestone:
        raise HTTPException(status_code=404, detail="Milestone not found")

    repo.delete_milestone(db, milestone)
    record_audit_event(
        db, actor_user_id=user.id, action="project.milestone.delete",
        resource_type="project", resource_id=project_id, metadata={"milestone_id": milestone_id},
    )


# ============================================================================
# Methodology Checklist
# ============================================================================
def list_checklist(db: Session, project_id: int, user: User) -> list[ProjectChecklistItemOut]:
    project = require_project_or_404(db, project_id)
    require_project_access(db, project, user)
    return [ProjectChecklistItemOut.model_validate(i) for i in repo.list_checklist_items(db, project_id)]


def checklist_coverage(db: Session, project_id: int, user: User) -> ProjectChecklistCoverageOut:
    project = require_project_or_404(db, project_id)
    require_project_access(db, project, user)
    total, done = repo.checklist_counts(db, project_id)
    pct = round((done / total) * 100, 1) if total else 0.0
    by_category = repo.checklist_counts_by_category(db, project_id)
    return ProjectChecklistCoverageOut(
        total_items=total, done_items=done, coverage_pct=pct, by_category=by_category,
    )


def create_checklist_item(db: Session, project_id: int, payload, user: User) -> ProjectChecklistItemOut:
    project = require_project_or_404(db, project_id)
    if not _can_edit_checklist(db, project, user):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    status = payload.status or "Not Started"
    _validate_checklist_status(status)
    if payload.linked_finding_id is not None:
        if not db.query(Finding).filter(Finding.id == payload.linked_finding_id).first():
            raise HTTPException(status_code=400, detail="linked_finding_id does not reference an existing finding")

    item = repo.create_checklist_item(
        db, project_id=project.id, category=payload.category, item_text=payload.item_text,
        status=status, notes=payload.notes, linked_finding_id=payload.linked_finding_id,
        created_by=user.id,
    )
    record_audit_event(
        db, actor_user_id=user.id, action="project.checklist.create",
        resource_type="project", resource_id=project.id, metadata={"item_id": item.id},
    )
    return ProjectChecklistItemOut.model_validate(item)


def update_checklist_item(db: Session, project_id: int, item_id: int, payload, user: User) -> ProjectChecklistItemOut:
    project = require_project_or_404(db, project_id)
    if not _can_edit_checklist(db, project, user):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    item = repo.get_checklist_item(db, project_id, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Checklist item not found")

    fields = payload.model_dump(exclude_unset=True)
    if "status" in fields and fields["status"] is not None:
        _validate_checklist_status(fields["status"])
    if "linked_finding_id" in fields and fields["linked_finding_id"] is not None:
        if not db.query(Finding).filter(Finding.id == fields["linked_finding_id"]).first():
            raise HTTPException(status_code=400, detail="linked_finding_id does not reference an existing finding")

    item = repo.update_checklist_item(db, item, fields)
    record_audit_event(
        db, actor_user_id=user.id, action="project.checklist.update",
        resource_type="project", resource_id=project_id, metadata={"item_id": item.id},
    )
    return ProjectChecklistItemOut.model_validate(item)


def delete_checklist_item(db: Session, project_id: int, item_id: int, user: User) -> None:
    project = require_project_or_404(db, project_id)
    if not _can_edit_checklist(db, project, user):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    item = repo.get_checklist_item(db, project_id, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Checklist item not found")

    repo.delete_checklist_item(db, item)
    record_audit_event(
        db, actor_user_id=user.id, action="project.checklist.delete",
        resource_type="project", resource_id=project_id, metadata={"item_id": item_id},
    )


# ============================================================================
# Comments / Collaboration
# ============================================================================
def _serialize_comment(comment, usernames: dict) -> ProjectCommentOut:
    out = ProjectCommentOut.model_validate(comment)
    out.created_by_username = usernames.get(comment.created_by)
    return out


def list_comments(db: Session, project_id: int, user: User) -> list[ProjectCommentOut]:
    project = require_project_or_404(db, project_id)
    require_project_access(db, project, user)

    comments = repo.list_comments(db, project_id)
    usernames = repo.batch_usernames(db, {c.created_by for c in comments})
    return [_serialize_comment(c, usernames) for c in comments]


def create_comment(db: Session, project_id: int, payload, user: User) -> ProjectCommentOut:
    project = require_project_or_404(db, project_id)
    require_project_access(db, project, user)

    if payload.parent_comment_id is not None:
        parent = repo.get_comment(db, project_id, payload.parent_comment_id)
        if not parent:
            raise HTTPException(status_code=400, detail="parent_comment_id does not reference a comment on this project")
        if parent.parent_comment_id is not None:
            raise HTTPException(status_code=400, detail="Replies can only be one level deep")

    comment = repo.create_comment(
        db, project_id=project.id, parent_comment_id=payload.parent_comment_id,
        body=payload.body, is_client_visible=bool(payload.is_client_visible),
        created_by=user.id,
    )
    record_audit_event(
        db, actor_user_id=user.id, action="project.comment.create",
        resource_type="project", resource_id=project.id, metadata={"comment_id": comment.id},
    )
    return _serialize_comment(comment, {user.id: user.username})


def update_comment(db: Session, project_id: int, comment_id: int, payload, user: User) -> ProjectCommentOut:
    project = require_project_or_404(db, project_id)
    require_project_access(db, project, user)

    comment = repo.get_comment(db, project_id, comment_id)
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    if comment.created_by != user.id and not _is_full_access(user):
        raise HTTPException(status_code=403, detail="You can only edit your own comments")

    comment = repo.update_comment(db, comment, {"body": payload.body})
    record_audit_event(
        db, actor_user_id=user.id, action="project.comment.update",
        resource_type="project", resource_id=project_id, metadata={"comment_id": comment.id},
    )
    usernames = repo.batch_usernames(db, {comment.created_by})
    return _serialize_comment(comment, usernames)


def resolve_comment(db: Session, project_id: int, comment_id: int, user: User, *, resolved: bool) -> ProjectCommentOut:
    project = require_project_or_404(db, project_id)
    require_project_access(db, project, user)

    comment = repo.get_comment(db, project_id, comment_id)
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")

    fields = {"resolved_at": datetime.utcnow(), "resolved_by": user.id} if resolved else {"resolved_at": None, "resolved_by": None}
    comment = repo.update_comment(db, comment, fields)
    record_audit_event(
        db, actor_user_id=user.id,
        action="project.comment.resolve" if resolved else "project.comment.unresolve",
        resource_type="project", resource_id=project_id, metadata={"comment_id": comment.id},
    )
    usernames = repo.batch_usernames(db, {comment.created_by})
    return _serialize_comment(comment, usernames)


def delete_comment(db: Session, project_id: int, comment_id: int, user: User) -> None:
    project = require_project_or_404(db, project_id)
    require_project_access(db, project, user)

    comment = repo.get_comment(db, project_id, comment_id)
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    if comment.created_by != user.id and not _is_full_access(user):
        raise HTTPException(status_code=403, detail="You can only delete your own comments")

    repo.delete_comment(db, comment)
    record_audit_event(
        db, actor_user_id=user.id, action="project.comment.delete",
        resource_type="project", resource_id=project_id, metadata={"comment_id": comment_id},
    )


# ============================================================================
# Closure / Archival
# ============================================================================
def closure_readiness(db: Session, project_id: int, user: User) -> ProjectClosureReadinessOut:
    project = require_project_or_404(db, project_id)
    require_project_access(db, project, user)

    severities = repo.open_findings_by_severity_for_project(db, project_id, OPEN_FINDING_STATUSES)
    open_critical = severities.get("Critical", 0)
    open_high = severities.get("High", 0)

    total, done = repo.checklist_counts(db, project_id)
    coverage_pct = round((done / total) * 100, 1) if total else 0.0

    blockers = []
    if open_critical:
        blockers.append(f"{open_critical} open Critical finding(s)")
    if open_high:
        blockers.append(f"{open_high} open High finding(s)")
    if not project.roe_locked:
        blockers.append("Scope & Rules of Engagement is not locked")

    return ProjectClosureReadinessOut(
        ready=not blockers,
        blockers=blockers,
        open_critical_findings=open_critical,
        open_high_findings=open_high,
        checklist_coverage_pct=coverage_pct,
        scope_locked=project.roe_locked,
        client_signoff_captured=project.client_signoff_at is not None,
    )


def close_project(db: Session, project_id: int, user: User) -> ProjectOut:
    require_full_access(user)
    readiness = closure_readiness(db, project_id, user)
    if not readiness.ready:
        raise HTTPException(
            status_code=400,
            detail={"message": "Project is not ready to close", "blockers": readiness.blockers},
        )

    project = require_project_or_404(db, project_id)
    project = repo.update_fields(
        db, project, {"status": "Closed", "closed_at": datetime.utcnow(), "closed_by": user.id},
    )
    record_audit_event(
        db, actor_user_id=user.id, action="project.close",
        resource_type="project", resource_id=project.id,
    )
    return _serialize_projects_batch(db, [project])[0]


def reopen_project(db: Session, project_id: int, user: User) -> ProjectOut:
    require_full_access(user)
    project = require_project_or_404(db, project_id)
    if project.status != "Closed":
        raise HTTPException(status_code=400, detail="Project is not closed")

    project = repo.update_fields(
        db, project, {"status": "Active", "closed_at": None, "closed_by": None},
    )
    record_audit_event(
        db, actor_user_id=user.id, action="project.reopen",
        resource_type="project", resource_id=project.id,
    )
    return _serialize_projects_batch(db, [project])[0]


def record_signoff(db: Session, project_id: int, payload, user: User) -> ProjectOut:
    require_full_access(user)
    project = require_project_or_404(db, project_id)

    project = repo.update_fields(
        db, project, {"client_signoff_at": datetime.utcnow(), "client_signoff_by": user.id},
    )
    record_audit_event(
        db, actor_user_id=user.id, action="project.signoff",
        resource_type="project", resource_id=project.id,
        metadata={"note": payload.note} if payload.note else None,
    )
    return _serialize_projects_batch(db, [project])[0]


def closure_summary(db: Session, project_id: int, user: User) -> ProjectClosureSummaryOut:
    project = require_project_or_404(db, project_id)
    require_project_access(db, project, user)

    all_statuses = OPEN_FINDING_STATUSES + ["Fixed", "Accepted Risk", "Closed"]
    findings_by_severity = repo.open_findings_by_severity_for_project(db, project_id, all_statuses)

    total, done = repo.checklist_counts(db, project_id)
    coverage_pct = round((done / total) * 100, 1) if total else 0.0

    team_size = len(repo.list_team_members(db, project_id))
    milestone_count = len(repo.list_milestones(db, project_id))

    duration_days = None
    if project.start_date and project.end_date:
        duration_days = (project.end_date - project.start_date).days

    return ProjectClosureSummaryOut(
        status=project.status,
        closed_at=project.closed_at,
        findings_by_severity=findings_by_severity,
        checklist_coverage_pct=coverage_pct,
        team_size=team_size,
        milestone_count=milestone_count,
        duration_days=duration_days,
    )
