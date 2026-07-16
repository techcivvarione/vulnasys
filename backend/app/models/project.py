from datetime import datetime
from sqlalchemy import String, Date, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    client_name: Mapped[str] = mapped_column(String(200), nullable=False)

    environment: Mapped[str] = mapped_column(String(50))  # Prod / UAT / Dev
    status: Mapped[str] = mapped_column(String(50), default="Active")

    start_date: Mapped[Date] = mapped_column(Date)
    end_date: Mapped[Date] = mapped_column(Date, nullable=True)

    # NEW METADATA (ALL OPTIONAL)
    client_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    report_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    engagement_type: Mapped[str | None] = mapped_column(String(50), nullable=True)

    testing_standards: Mapped[list | None] = mapped_column(JSON, nullable=True)
    compliance_context: Mapped[list | None] = mapped_column(JSON, nullable=True)

    team_lead: Mapped[str | None] = mapped_column(String(100), nullable=True)
    project_owner: Mapped[str | None] = mapped_column(String(100), nullable=True)

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
