from datetime import datetime
from sqlalchemy import String, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


# Allowed values enforced at the API layer (app/api/clients.py), matching
# the existing convention used for Finding.severity/status (see
# app/core/constants.py, app/api/findings.py) rather than a DB-level CHECK
# constraint, for consistency with the rest of this codebase.
ALLOWED_CLIENT_STATUSES = {"Active", "Prospect", "Archived"}


class Client(Base):
    """
    PRD Module 2 (Clients & Contacts). Fields follow PRD Section 6.3's
    `clients` table (name, industry, account_owner_id, status, created_at)
    plus the timestamp/audit conventions already used by every other model
    in this codebase (created_by, created_at, updated_at).

    `organization_id` from the PRD's multi-tenant design is intentionally
    omitted -- this codebase is still single-tenant (PRD Roadmap Module 1,
    unbuilt), matching every other table here.

    `deleted_at` is a soft-delete marker, separate from the business-level
    `status` field. "Archived" is a normal, visible business status (a
    client relationship that has ended); a soft-deleted client is hidden
    from default list views entirely and only reachable via restore. This
    is a new pattern in this codebase (no other entity supports delete
    yet); everywhere else uses append-only data.

    Future Engagement linkage (explicitly deferred, not built in this
    module): a future `engagements` table would add `client_id` as a
    plain FK to `clients.id`, exactly like `client_contacts.client_id`
    below -- no change to this model is required to support that later.
    """

    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True, index=True)
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Active", index=True)

    account_owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True, index=True
    )

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Soft delete. NULL = active/visible. Non-null = archived-out of every
    # default query, restorable via POST /clients/{id}/restore.
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
