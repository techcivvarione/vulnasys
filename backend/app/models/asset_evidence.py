from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

# PRD Module 4 -- Evidence tab (explicitly NOT Findings). Text-based types
# store their content in `content`; file-based types store a path in
# `file_path`. Exactly one of the two is populated, enforced at the
# service layer per evidence_type.
ALLOWED_EVIDENCE_TYPES = {
    "http_request",
    "http_response",
    "burp_request",
    "burp_response",
    "nmap_output",
    "command_output",
    "log",
    "file",
    "image",
}
TEXT_EVIDENCE_TYPES = {
    "http_request", "http_response", "burp_request", "burp_response",
    "nmap_output", "command_output", "log",
}
FILE_EVIDENCE_TYPES = {"file", "image"}


class AssetEvidence(Base):
    __tablename__ = "asset_evidence"

    id: Mapped[int] = mapped_column(primary_key=True)

    asset_id: Mapped[int] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    evidence_type: Mapped[str] = mapped_column(String(20), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    original_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    tags: Mapped[list | None] = mapped_column(JSON, nullable=True)

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
