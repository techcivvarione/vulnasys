from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.project import Project
from app.models.user import User
from app.api.schemas.project import ProjectCreate, ProjectOut
from app.deps.auth import require_role
from app.auth.deps import get_current_user
from app.core.audit import record_audit_event
from app.core.csrf import verify_csrf

router = APIRouter(prefix="/projects", tags=["projects"])


# CREATE PROJECT (Admin, Team Lead)
@router.post("/", response_model=ProjectOut)
def create_project(
    payload: ProjectCreate,
    user: User = Depends(require_role("Admin", "Team Lead")),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    project = Project(
        name=payload.name,
        client_name=payload.client_name,
        environment=payload.environment,
        start_date=payload.start_date,
        end_date=payload.end_date,

        client_type=payload.client_type,
        report_type=payload.report_type,
        engagement_type=payload.engagement_type,
        testing_standards=payload.testing_standards,
        compliance_context=payload.compliance_context,
        team_lead=payload.team_lead,
        project_owner=payload.project_owner,

        created_by=user.id,
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="project.create",
        resource_type="project",
        resource_id=project.id,
    )

    return project


# LIST PROJECTS
@router.get("/", response_model=list[ProjectOut])
def list_projects(
    response: Response,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Admin & Team Lead see all projects
    if user.role.name in ["Admin", "Team Lead"]:
        query = db.query(Project)
        total = query.count()
        response.headers["X-Total-Count"] = str(total)
        return query.order_by(Project.id.desc()).offset(offset).limit(limit).all()

    # Analysts: empty list for now (assets will drive access later --
    # unchanged from previous behavior, out of scope for Phase 1)
    response.headers["X-Total-Count"] = "0"
    return []
