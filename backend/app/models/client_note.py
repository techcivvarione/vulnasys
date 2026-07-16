from datetime import datetime
from sqlalchemy import Text, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class ClientNote(Base):
    """
    Freeform relationship notes for a Client, feeding the Client Profile
    "Overview" tab's relationship timeline (PRD Section 3, Module 2) along
    with the audit-log-derived activity feed (see /clients/{id}/activity
    in app/api/clients.py). Not a named table in the PRD's Section 6.3
    schema; implemented as a straightforward CRM note-taking table
    following the same author+timestamp convention as every other entity
    in this codebase (created_by/created_at/updated_at).
    """

    __tablename__ = "client_notes"

    id: Mapped[int] = mapped_column(primary_key=True)

    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True
    )

    body: Mapped[str] = mapped_column(Text, nullable=False)

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
