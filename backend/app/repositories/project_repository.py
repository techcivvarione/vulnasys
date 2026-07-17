"""
Data-access layer for Module 3 (Projects / Engagements).

Pure SQLAlchemy query/mutation functions. No HTTP concerns (no
HTTPException), no RBAC checks, no audit logging -- those all live in
app/services/project_service.py. This split is new to the codebase as of
this module (Dashboard and Clients both put everything in the router);
Projects is the first module built under the "Service Layer + Repository
Layer, thin routers" rule.

Every function takes a `Session` explicitly and does not commit unless
noted -- callers (the service layer) own the transaction boundary so a
multi-step operation (e.g. "create project, then sync client_name") can be
one atomic commit.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, or_, case
from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.project_team_member import ProjectTeamMember
from app.models.project_milestone import ProjectMilestone
from app.models.project_checklist_item import ProjectChecklistItem
from app.models.project_comment import ProjectComment
from app.models.project_scope_exception import ProjectScopeException
from app.models.asset import Asset
from app.models.asset_user import AssetUser
from app.models.finding import Finding
from app.models.user import User


# ============================================================================
# Project
# ============================================================================
def get_by_id(db: Session, project_id: int) -> Project | None:
    return db.query(Project).filter(Project.id == project_id).first()


def list_projects(
    db: Session,
    *,
    include_deleted: bool = False,
    search: str | None = None,
    status: str | None = None,
    engagement_type: str | None = None,
    client_id: int | None = None,
    team_lead: str | None = None,
    only_project_ids: set[int] | None = None,
    sort_by: str = "created_at",
    sort_dir: str = "desc",
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Project], int]:
    query = db.query(Project)

    if not include_deleted:
        query = query.filter(Project.deleted_at.is_(None))
    if status:
        query = query.filter(Project.status == status)
    if engagement_type:
        query = query.filter(Project.engagement_type == engagement_type)
    if client_id:
        query = query.filter(Project.client_id == client_id)
    if team_lead:
        query = query.filter(Project.team_lead == team_lead)
    if search:
        like = f"%{search}%"
        query = query.filter(or_(Project.name.ilike(like), Project.client_name.ilike(like)))
    if only_project_ids is not None:
        query = query.filter(Project.id.in_(only_project_ids))

    total = query.count()

    sort_col = getattr(Project, sort_by)
    sort_col = sort_col.desc() if sort_dir == "desc" else sort_col.asc()

    items = query.order_by(sort_col).offset(offset).limit(limit).all()
    return items, total


def create(db: Session, **fields) -> Project:
    project = Project(**fields)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def update_fields(db: Session, project: Project, fields: dict) -> Project:
    for key, value in fields.items():
        setattr(project, key, value)
    db.commit()
    db.refresh(project)
    return project


# ============================================================================
# Team & Assignments
# ============================================================================
def list_team_members(db: Session, project_id: int) -> list[ProjectTeamMember]:
    return (
        db.query(ProjectTeamMember)
        .filter(ProjectTeamMember.project_id == project_id)
        .order_by(ProjectTeamMember.created_at.asc())
        .all()
    )


def get_team_member(db: Session, project_id: int, member_id: int) -> ProjectTeamMember | None:
    return (
        db.query(ProjectTeamMember)
        .filter(ProjectTeamMember.id == member_id, ProjectTeamMember.project_id == project_id)
        .first()
    )


def get_team_member_by_user(db: Session, project_id: int, user_id: int) -> ProjectTeamMember | None:
    return (
        db.query(ProjectTeamMember)
        .filter(ProjectTeamMember.project_id == project_id, ProjectTeamMember.user_id == user_id)
        .first()
    )


def is_team_member(db: Session, project_id: int, user_id: int) -> bool:
    return get_team_member_by_user(db, project_id, user_id) is not None


def add_team_member(db: Session, **fields) -> ProjectTeamMember:
    member = ProjectTeamMember(**fields)
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


def update_team_member(db: Session, member: ProjectTeamMember, role_on_project: str) -> ProjectTeamMember:
    member.role_on_project = role_on_project
    db.commit()
    db.refresh(member)
    return member


def delete_team_member(db: Session, member: ProjectTeamMember) -> None:
    db.delete(member)
    db.commit()


def project_ids_for_user(db: Session, user_id: int) -> set[int]:
    """Every project a user is explicitly assigned to via project_team_members."""
    rows = db.query(ProjectTeamMember.project_id).filter(ProjectTeamMember.user_id == user_id).all()
    return {r[0] for r in rows}


# ============================================================================
# Milestones / Timeline
# ============================================================================
def list_milestones(db: Session, project_id: int) -> list[ProjectMilestone]:
    return (
        db.query(ProjectMilestone)
        .filter(ProjectMilestone.project_id == project_id)
        .order_by(ProjectMilestone.due_date.asc().nullslast(), ProjectMilestone.created_at.asc())
        .all()
    )


def get_milestone(db: Session, project_id: int, milestone_id: int) -> ProjectMilestone | None:
    return (
        db.query(ProjectMilestone)
        .filter(ProjectMilestone.id == milestone_id, ProjectMilestone.project_id == project_id)
        .first()
    )


def create_milestone(db: Session, **fields) -> ProjectMilestone:
    milestone = ProjectMilestone(**fields)
    db.add(milestone)
    db.commit()
    db.refresh(milestone)
    return milestone


def update_milestone(db: Session, milestone: ProjectMilestone, fields: dict) -> ProjectMilestone:
    for key, value in fields.items():
        setattr(milestone, key, value)
    db.commit()
    db.refresh(milestone)
    return milestone


def delete_milestone(db: Session, milestone: ProjectMilestone) -> None:
    db.delete(milestone)
    db.commit()


# ============================================================================
# Methodology Checklist
# ============================================================================
def list_checklist_items(db: Session, project_id: int) -> list[ProjectChecklistItem]:
    return (
        db.query(ProjectChecklistItem)
        .filter(ProjectChecklistItem.project_id == project_id)
        .order_by(ProjectChecklistItem.category.asc(), ProjectChecklistItem.created_at.asc())
        .all()
    )


def get_checklist_item(db: Session, project_id: int, item_id: int) -> ProjectChecklistItem | None:
    return (
        db.query(ProjectChecklistItem)
        .filter(ProjectChecklistItem.id == item_id, ProjectChecklistItem.project_id == project_id)
        .first()
    )


def create_checklist_item(db: Session, **fields) -> ProjectChecklistItem:
    item = ProjectChecklistItem(**fields)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def update_checklist_item(db: Session, item: ProjectChecklistItem, fields: dict) -> ProjectChecklistItem:
    for key, value in fields.items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


def delete_checklist_item(db: Session, item: ProjectChecklistItem) -> None:
    db.delete(item)
    db.commit()


def checklist_counts(db: Session, project_id: int) -> tuple[int, int]:
    """(total_items, done_items) for a project's checklist."""
    total = db.query(ProjectChecklistItem).filter(ProjectChecklistItem.project_id == project_id).count()
    done = (
        db.query(ProjectChecklistItem)
        .filter(ProjectChecklistItem.project_id == project_id, ProjectChecklistItem.status == "Done")
        .count()
    )
    return total, done


def checklist_counts_by_category(db: Session, project_id: int) -> list[dict]:
    rows = (
        db.query(
            ProjectChecklistItem.category,
            func.count(ProjectChecklistItem.id),
            func.sum(case((ProjectChecklistItem.status == "Done", 1), else_=0)),
        )
        .filter(ProjectChecklistItem.project_id == project_id)
        .group_by(ProjectChecklistItem.category)
        .all()
    )
    return [
        {"category": cat, "total": total, "done": int(done or 0)}
        for cat, total, done in rows
    ]


def batch_checklist_coverage(db: Session, project_ids: list[int]) -> dict[int, float]:
    """Coverage % per project, batched to avoid N+1 in the list view."""
    if not project_ids:
        return {}
    rows = (
        db.query(
            ProjectChecklistItem.project_id,
            func.count(ProjectChecklistItem.id),
            func.sum(case((ProjectChecklistItem.status == "Done", 1), else_=0)),
        )
        .filter(ProjectChecklistItem.project_id.in_(project_ids))
        .group_by(ProjectChecklistItem.project_id)
        .all()
    )
    out = {}
    for pid, total, done in rows:
        out[pid] = round((int(done or 0) / total) * 100, 1) if total else 0.0
    return out


# ============================================================================
# Comments / Collaboration
# ============================================================================
def list_comments(db: Session, project_id: int) -> list[ProjectComment]:
    return (
        db.query(ProjectComment)
        .filter(ProjectComment.project_id == project_id)
        .order_by(ProjectComment.created_at.asc())
        .all()
    )


def get_comment(db: Session, project_id: int, comment_id: int) -> ProjectComment | None:
    return (
        db.query(ProjectComment)
        .filter(ProjectComment.id == comment_id, ProjectComment.project_id == project_id)
        .first()
    )


def create_comment(db: Session, **fields) -> ProjectComment:
    comment = ProjectComment(**fields)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


def update_comment(db: Session, comment: ProjectComment, fields: dict) -> ProjectComment:
    for key, value in fields.items():
        setattr(comment, key, value)
    db.commit()
    db.refresh(comment)
    return comment


def delete_comment(db: Session, comment: ProjectComment) -> None:
    db.delete(comment)
    db.commit()


# ============================================================================
# Scope Exceptions
# ============================================================================
def list_scope_exceptions(db: Session, project_id: int) -> list[ProjectScopeException]:
    return (
        db.query(ProjectScopeException)
        .filter(ProjectScopeException.project_id == project_id)
        .order_by(ProjectScopeException.created_at.desc())
        .all()
    )


def get_scope_exception(db: Session, project_id: int, exception_id: int) -> ProjectScopeException | None:
    return (
        db.query(ProjectScopeException)
        .filter(ProjectScopeException.id == exception_id, ProjectScopeException.project_id == project_id)
        .first()
    )


def create_scope_exception(db: Session, **fields) -> ProjectScopeException:
    exc = ProjectScopeException(**fields)
    db.add(exc)
    db.commit()
    db.refresh(exc)
    return exc


def delete_scope_exception(db: Session, exc: ProjectScopeException) -> None:
    db.delete(exc)
    db.commit()


# ============================================================================
# Cross-module reads (Assets / Findings) -- read-only, no changes to those
# modules' own tables/routers.
# ============================================================================
def assets_for_project(db: Session, project_id: int) -> list[Asset]:
    return db.query(Asset).filter(Asset.project_id == project_id).order_by(Asset.name.asc()).all()


def open_findings_by_severity_for_project(db: Session, project_id: int, open_statuses: list[str]) -> dict[str, int]:
    rows = (
        db.query(Finding.severity, func.count(Finding.id))
        .join(Asset, Asset.id == Finding.asset_id)
        .filter(Asset.project_id == project_id, Finding.status.in_(open_statuses))
        .group_by(Finding.severity)
        .all()
    )
    return dict(rows)


def batch_open_findings_by_severity(
    db: Session, project_ids: list[int], open_statuses: list[str]
) -> dict[int, dict[str, int]]:
    """Same as above but batched across many projects for the list view."""
    if not project_ids:
        return {}
    rows = (
        db.query(Asset.project_id, Finding.severity, func.count(Finding.id))
        .join(Finding, Finding.asset_id == Asset.id)
        .filter(Asset.project_id.in_(project_ids), Finding.status.in_(open_statuses))
        .group_by(Asset.project_id, Finding.severity)
        .all()
    )
    out: dict[int, dict[str, int]] = {pid: {} for pid in project_ids}
    for pid, sev, count in rows:
        out[pid][sev] = count
    return out


def batch_team_sizes(db: Session, project_ids: list[int]) -> dict[int, int]:
    if not project_ids:
        return {}
    rows = (
        db.query(ProjectTeamMember.project_id, func.count(ProjectTeamMember.id))
        .filter(ProjectTeamMember.project_id.in_(project_ids))
        .group_by(ProjectTeamMember.project_id)
        .all()
    )
    return dict(rows)


def assigned_counts_for_user_on_project(db: Session, project_id: int, user_id: int) -> tuple[int, int]:
    """(assigned_assets_count, assigned_findings_count) for one user on one
    project, via the existing AssetUser scoping table (Dashboard/My Work
    convention) restricted to this project's assets."""
    asset_ids = [
        row[0]
        for row in db.query(AssetUser.asset_id)
        .join(Asset, Asset.id == AssetUser.asset_id)
        .filter(Asset.project_id == project_id, AssetUser.user_id == user_id)
        .all()
    ]
    if not asset_ids:
        return 0, 0
    findings_count = db.query(Finding).filter(Finding.asset_id.in_(asset_ids)).count()
    return len(asset_ids), findings_count


def batch_usernames(db: Session, user_ids: set[int]) -> dict[int, str]:
    if not user_ids:
        return {}
    return {u.id: u.username for u in db.query(User).filter(User.id.in_(user_ids)).all()}
