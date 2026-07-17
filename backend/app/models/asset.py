from datetime import datetime
from sqlalchemy import String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

# Allowed values enforced at the service layer (app/services/assets/core_service.py),
# matching the existing convention used by Client.status / Project.status.
ALLOWED_ASSET_CRITICALITY = {"Critical", "High", "Medium", "Low"}
ALLOWED_ASSET_STATUSES = {"Active", "Under Review", "Retired"}


class Asset(Base):
    """
    Module 4 additions (business_criticality, owner_id, status) are all
    additive/nullable-or-defaulted columns below the original Phase-1/2
    fields -- POST/GET /assets/ keeps its exact existing contract.
    "Host/IP" in the Module 4 spec maps to the existing `identifier`
    column; no new column was needed for it.
    """

    __tablename__ = "assets"

    id: Mapped[int] = mapped_column(primary_key=True)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )

    # EXISTING FIELDS (UNCHANGED)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    asset_type: Mapped[str] = mapped_column(String(50), nullable=False)
    identifier: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=True)

    # NEW OPTIONAL METADATA (PHASE 2)
    environment: Mapped[str | None] = mapped_column(String(50), nullable=True)
    version: Mapped[str | None] = mapped_column(String(50), nullable=True)

    authentication_required: Mapped[bool] = mapped_column(
        Boolean, default=False
    )

    in_scope: Mapped[bool] = mapped_column(
        Boolean, default=True
    )

    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # ------------------------------------------------------------------
    # Module 4 additions (all additive/defaulted -- backward compatible)
    # ------------------------------------------------------------------
    business_criticality: Mapped[str] = mapped_column(String(20), default="Medium", nullable=False)
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(20), default="Active", nullable=False)
