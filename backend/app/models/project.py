from datetime import datetime
from sqlalchemy import String, Date, DateTime, ForeignKey, JSON, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

# Allowed values enforced at the service layer (app/services/project_service.py),
# matching the existing convention used for Client.status / Finding.severity
# rather than a DB-level CHECK constraint.
ALLOWED_PROJECT_STATUSES = {"Active", "On Hold", "Closed"}
ALLOWED_METHODOLOGY_STANDARDS = {"OWASP WSTG", "PTES", "OSSTMM", "NIST", "MITRE ATT&CK"}


class Project(Base):
    """
    PRD Module 3 (Projects / Engagements).

    Columns above the `created_by`/timestamps line are the original
    Phase-1/2 schema and are untouched -- every existing consumer
    (POST/GET /projects/, Assets module's project_id FK, Clients module's
    read-only client_name match in GET /clients/{id}/projects) keeps
    working unchanged.

    Columns below that line are additive, all nullable/defaulted, added for
    Module 3: Scope & ROE, Team & Assignments, Methodology Checklist,
    Comments, and Closure/Archival pages from the PRD. See
    app/services/project_service.py module docstring for the full list of
    PRD Module 3 items deliberately deferred (Gantt drag UI, e-signature,
    AI features, Client Portal views, Retest/Report settings that depend
    on modules 7/8 which don't exist yet).

    `client_id` is an optional FK to `clients.id` (Module 2). It is kept
    in sync with the legacy `client_name` string field by the service
    layer on create/update, so every existing consumer that matches on
    `client_name` (notably Clients module's linked-projects endpoint,
    which is frozen and was NOT modified for this module) keeps working
    whether or not a project has been linked to a real Client row.

    `deleted_at` follows the same soft-delete pattern introduced by the
    Client model: NULL = visible, non-null = archived out of default
    list views, restorable.
    """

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

    # ------------------------------------------------------------------
    # Module 3 additions (all additive/nullable -- backward compatible)
    # ------------------------------------------------------------------

    client_id: Mapped[int | None] = mapped_column(
        ForeignKey("clients.id"), nullable=True, index=True
    )

    # Scope & Rules of Engagement
    roe_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    roe_locked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    emergency_contact_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    emergency_contact_phone: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Methodology
    methodology_standard: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Closure / sign-off
    client_signoff_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    client_signoff_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    closed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    # Soft delete (archive), same convention as Client.deleted_at.
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
