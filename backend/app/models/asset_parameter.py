from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

ALLOWED_PARAMETER_LOCATIONS = {"query", "body", "header", "cookie", "path"}


class AssetParameter(Base):
    """PRD Module 4 -- Parameters tab. Belongs to one AssetEndpoint (not
    directly to the Asset) -- every real API/web parameter is scoped to a
    specific route, matching how Burp/PlexTrac model them. The asset-level
    "Parameters" tab is a flat, read-side join across all of an asset's
    endpoints (see app/repositories/assets/parameter_repository.py)."""

    __tablename__ = "asset_parameters"

    id: Mapped[int] = mapped_column(primary_key=True)

    endpoint_id: Mapped[int] = mapped_column(
        ForeignKey("asset_endpoints.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    location: Mapped[str] = mapped_column(String(20), nullable=False)
    param_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
