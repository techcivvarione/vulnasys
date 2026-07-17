from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

# PRD Module 3, "Methodology Checklist". `category` is free-text (the
# methodology standard on the parent Project determines which categories
# make sense -- e.g. OWASP WSTG's "Authentication Testing" -- but is not
# constrained at the DB layer since standards/categories are numerous and
# versioned; validated loosely at the service layer instead).
ALLOWED_CHECKLIST_STATUSES = {"Not Started", "In Progress", "Done", "N/A"}


class ProjectChecklistItem(Base):
    __tablename__ = "project_checklist_items"

    id: Mapped[int] = mapped_column(primary_key=True)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category: Mapped[str] = mapped_column(String(150), nullable=False)
    item_text: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Not Started")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Optional link to a Finding that substantiates coverage of this
    # checklist item (Findings module, read-only reference -- no change to
    # app/models/finding.py or app/api/findings.py).
    linked_finding_id: Mapped[int | None] = mapped_column(
        ForeignKey("findings.id", ondelete="SET NULL"), nullable=True, index=True
    )

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
