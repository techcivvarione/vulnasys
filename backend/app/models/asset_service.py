from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

# PRD Module 4, "Services" tab.
ALLOWED_SERVICE_TYPES = {"HTTP", "HTTPS", "SSH", "FTP", "SMTP", "DNS", "Database", "Custom"}
ALLOWED_SERVICE_STATES = {"open", "closed", "filtered"}


class AssetService(Base):
    """A discovered network service on an Asset (port/protocol/banner).
    Named AssetService to avoid colliding with the unrelated app-layer
    "service" concept (this is a data row, not a Python service class)."""

    __tablename__ = "asset_services"

    id: Mapped[int] = mapped_column(primary_key=True)

    asset_id: Mapped[int] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    service_type: Mapped[str] = mapped_column(String(20), nullable=False)
    port: Mapped[int | None] = mapped_column(Integer, nullable=True)
    protocol: Mapped[str | None] = mapped_column(String(10), nullable=True)
    state: Mapped[str] = mapped_column(String(20), default="open", nullable=False)
    banner: Mapped[str | None] = mapped_column(Text, nullable=True)
    version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
