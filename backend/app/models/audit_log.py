from datetime import datetime
from sqlalchemy import String, Integer, DateTime, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class AuditLog(Base):
    """
    Append-only record of security-relevant actions: logins, logouts,
    admin actions (user creation, role changes), and finding edits.

    Added in Phase 1 (audit Section 2.5 / 5.1 / 17.2) -- previously there was
    no audit trail of any kind in the system.
    """

    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Nullable because some events (e.g. a failed login with an unknown
    # email) happen before we know which user, if any, is involved.
    actor_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )

    action: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    resource_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    event_metadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
