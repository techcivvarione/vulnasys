from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class AssetScreenshot(Base):
    """PRD Module 4 -- Screenshots tab. `file_path` is a path relative to
    settings.UPLOAD_DIR (never a client-supplied absolute path -- the
    service layer generates it), served back out through an authenticated
    download endpoint. Soft-delete via `deleted_at`, same convention as
    Client/Project archival."""

    __tablename__ = "asset_screenshots"

    id: Mapped[int] = mapped_column(primary_key=True)

    asset_id: Mapped[int] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    caption: Mapped[str | None] = mapped_column(String(300), nullable=True)
    tags: Mapped[list | None] = mapped_column(JSON, nullable=True)

    uploaded_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
