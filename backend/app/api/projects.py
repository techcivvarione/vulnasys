from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.project import Project
from app.models.user import User
from app.api.schemas.project import ProjectCreate, ProjectOut
from app.deps.auth import require_role
from app.auth.deps import get_current_user

router = APIRouter(prefix="/projects", tags=["projects"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# CREATE PROJECT (Admin, Team Lead)
@router.post("/", response_model=ProjectOut)
def create_project(
    payload: ProjectCreate,
    user: User = Depends(require_role("Admin", "Team Lead")),
    db: Session = Depends(get_db),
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
    return project


# LIST PROJECTS
@router.get("/", response_model=list[ProjectOut])
def list_projects(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Phase 2 Step 1:
    # Admin & Team Lead see all projects
    if user.role.name in ["Admin", "Team Lead"]:
        return db.query(Project).all()

    # Analysts: empty list for now (assets will drive access later)
    return []
