from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class ProjectScopeException(Base):
    """
    PRD Module 3, "Scope & Rules of Engagement" -> Exceptions log. Free-text
    entries documenting deviations from the documented in/out-of-scope asset
    lists (which are the project's existing Asset rows, filtered by
    Asset.in_scope -- see app/services/project_service.py; no new table
    needed for those, the Assets module already has the flag).
    """

    __tablename__ = "project_scope_exceptions"

    id: Mapped[int] = mapped_column(primary_key=True)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
