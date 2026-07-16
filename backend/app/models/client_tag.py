from datetime import datetime
from sqlalchemy import String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class ClientTag(Base):
    """
    Tags for a Client. The PRD (Section 6.3) designs tagging as a generic
    polymorphic table (`tags` + a `taggable_type`/`taggable_id` join)
    reused across assets, findings, and projects. Building that generic
    system now would mean touching the Asset/Finding/Project modules,
    which is out of scope for a Clients-only change ("do not modify other
    modules"). This table applies the same tagging concept scoped to
    Clients only; a future generalization to the PRD's full polymorphic
    design would not require changing this table's shape.
    """

    __tablename__ = "client_tags"
    __table_args__ = (UniqueConstraint("client_id", "tag", name="uq_client_tag"),)

    id: Mapped[int] = mapped_column(primary_key=True)

    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tag: Mapped[str] = mapped_column(String(50), nullable=False)

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
