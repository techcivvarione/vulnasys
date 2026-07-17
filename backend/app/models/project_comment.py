from datetime import datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class ProjectComment(Base):
    """
    PRD Module 3, "Comments / Collaboration". Threaded via a self-referential
    `parent_comment_id` (one level of nesting is enforced at the service
    layer, matching the PRD's "New thread / Reply" model rather than
    unlimited nesting).

    `is_client_visible` is stored now so the data model doesn't need to
    change when the Client Portal (PRD roadmap item, not built yet) ships --
    but there is no client-facing surface today, so this flag currently only
    affects how the flag renders internally (a badge), not actual access
    control.
    """

    __tablename__ = "project_comments"

    id: Mapped[int] = mapped_column(primary_key=True)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    parent_comment_id: Mapped[int | None] = mapped_column(
        ForeignKey("project_comments.id", ondelete="CASCADE"), nullable=True, index=True
    )
    body: Mapped[str] = mapped_column(Text, nullable=False)
    is_client_visible: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    resolved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
