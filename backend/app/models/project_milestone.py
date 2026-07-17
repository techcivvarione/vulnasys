from datetime import datetime, date
from sqlalchemy import DateTime, Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

# PRD Module 3, "Timeline / Gantt": implemented as a real, sortable
# milestone list (title/phase/due_date/status) rather than a drag-and-drop
# Gantt chart with dependency lines -- the visual Gantt/dependency-graph UI
# is explicitly deferred (see app/services/project_service.py docstring).
ALLOWED_MILESTONE_PHASES = {"Recon", "Testing", "Reporting", "Retest"}
ALLOWED_MILESTONE_STATUSES = {"Not Started", "In Progress", "Done"}


class ProjectMilestone(Base):
    __tablename__ = "project_milestones"

    id: Mapped[int] = mapped_column(primary_key=True)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    phase: Mapped[str] = mapped_column(String(20), nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Not Started")

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
