from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, JSON, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class AssetNote(Base):
    """PRD Module 4 -- Notes tab. "Rich text" is implemented as plain
    multi-line/markdown-style text (no WYSIWYG editor exists anywhere in
    this codebase yet; adding one is a frontend-library decision out of
    scope for this pass) -- rendered with whitespace preserved on the
    frontend. `mentioned_user_ids` is populated by parsing `@username`
    tokens in `body` against real usernames at save time (service layer),
    not stored by the client. Edit history is NOT a separate table --
    every update writes an audit_log row with the previous body in
    `event_metadata`, so the full revision history is reconstructable from
    the existing Timeline/Activity feed (same convention as everywhere
    else "history" is needed in this codebase). Soft delete via
    `deleted_at`."""

    __tablename__ = "asset_notes"

    id: Mapped[int] = mapped_column(primary_key=True)

    asset_id: Mapped[int] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    body: Mapped[str] = mapped_column(Text, nullable=False)
    tags: Mapped[list | None] = mapped_column(JSON, nullable=True)
    mentioned_user_ids: Mapped[list | None] = mapped_column(JSON, nullable=True)

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
