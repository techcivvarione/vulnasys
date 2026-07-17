from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

# PRD Module 3, "Team & Assignments": role-on-project is distinct from the
# user's global RBAC role (app/models/role.py). A Team Lead globally can
# still be assigned as a plain "Tester" on a specific engagement.
ALLOWED_PROJECT_ROLES = {"Lead", "Tester", "Reviewer"}


class ProjectTeamMember(Base):
    __tablename__ = "project_team_members"
    __table_args__ = (
        UniqueConstraint("project_id", "user_id", name="uq_project_team_member"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role_on_project: Mapped[str] = mapped_column(String(20), nullable=False)

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
