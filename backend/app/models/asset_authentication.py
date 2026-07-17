from datetime import datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

ALLOWED_AUTH_TYPES = {"Form", "Basic", "OAuth2", "SAML", "API Key", "Custom"}


class AssetAuthentication(Base):
    """PRD Module 4 -- Authentication tab. Metadata only, by design: there
    is no `password` column anywhere on this model and there must never be
    one. `test_accounts` is a JSON list of `{"username": ..., "role": ...}`
    objects -- credentials/secrets are explicitly out of scope for storage
    here (see the module's "Credentials must NEVER be stored in plaintext"
    requirement); testers keep the actual secret in their own password
    manager, this table only records *that* a test account with a given
    username/role exists, for engagement record-keeping.
    """

    __tablename__ = "asset_authentication"

    id: Mapped[int] = mapped_column(primary_key=True)

    asset_id: Mapped[int] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    login_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    auth_type: Mapped[str] = mapped_column(String(20), nullable=False)
    roles: Mapped[list | None] = mapped_column(JSON, nullable=True)
    test_accounts: Mapped[list | None] = mapped_column(JSON, nullable=True)
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
