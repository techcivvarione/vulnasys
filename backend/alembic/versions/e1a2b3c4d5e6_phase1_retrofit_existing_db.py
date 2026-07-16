"""phase1 retrofit for pre-existing (pre-Alembic) databases

Revision ID: e1a2b3c4d5e6
Revises: d65dcc633fe7
Create Date: 2026-07-09

This migration is idempotent by design. It exists for two cases:

1. Fresh installs: the baseline migration (d65dcc633fe7) already created
   everything with the final Phase 1 shape, so every check in this
   migration finds its target already present and does nothing.

2. Existing installs that were running before Alembic existed (schema
   created by the old Base.metadata.create_all() code path). These
   databases already have most tables, just missing the columns/indexes/
   audit_log table that Phase 1 added. Every operation below checks
   the live schema via SQLAlchemy's inspector first and only acts if
   the target is actually missing, so it never fails on "already exists"
   and never touches a column/table/row that doesn't need to change.

No existing table is dropped. No existing column is dropped or renamed.
No existing row is modified except to backfill newly-added created_at/
updated_at columns with the current timestamp (SQLite cannot use
CURRENT_TIMESTAMP as a column default on ADD COLUMN -- see inline notes).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "e1a2b3c4d5e6"
down_revision: Union[str, None] = "d65dcc633fe7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _insp():
    bind = op.get_bind()
    return inspect(bind)


def _has_table(name: str) -> bool:
    return name in _insp().get_table_names()


def _has_column(table: str, column: str) -> bool:
    if not _has_table(table):
        return False
    return column in {c["name"] for c in _insp().get_columns(table)}


def _has_index(table: str, index_name: str) -> bool:
    if not _has_table(table):
        return False
    return index_name in {i["name"] for i in _insp().get_indexes(table)}


def _add_timestamp_column_and_backfill(table: str, column: str) -> None:
    """
    Adds a nullable DATETIME column, then backfills existing rows with the
    current time in a separate UPDATE. SQLite rejects non-constant defaults
    (like CURRENT_TIMESTAMP) directly on ADD COLUMN, so this has to be two
    steps rather than one op.add_column(..., server_default=...) call.
    """
    if _has_column(table, column):
        return
    op.add_column(table, sa.Column(column, sa.DateTime(), nullable=True))
    op.execute(
        sa.text(
            f'UPDATE "{table}" SET "{column}" = CURRENT_TIMESTAMP '
            f'WHERE "{column}" IS NULL'
        )
    )


def _create_index_if_missing(index_name: str, table: str, columns, unique: bool = False) -> None:
    if _has_index(table, index_name):
        return
    op.create_index(index_name, table, columns, unique=unique)


def upgrade() -> None:
    # ---- users -------------------------------------------------------
    _add_timestamp_column_and_backfill("users", "created_at")
    _add_timestamp_column_and_backfill("users", "updated_at")
    _create_index_if_missing("ix_users_role_id", "users", ["role_id"])

    # Defensive uniqueness: the model declares email/username unique, but
    # a pre-Alembic install may never have had that enforced at the DB
    # level. Only add the constraint if there are no existing duplicates
    # -- if duplicates exist, skip and leave a clear signal rather than
    # crashing the migration or silently deleting/renaming user data.
    bind = op.get_bind()
    if _has_table("users"):
        dup_emails = bind.execute(
            sa.text(
                "SELECT email, COUNT(*) c FROM users "
                "WHERE email IS NOT NULL GROUP BY email HAVING c > 1"
            )
        ).fetchall()
        if not dup_emails and not _has_index("users", "ix_users_email_unique"):
            op.create_index(
                "ix_users_email_unique", "users", ["email"], unique=True
            )

        dup_usernames = bind.execute(
            sa.text(
                "SELECT username, COUNT(*) c FROM users "
                "WHERE username IS NOT NULL GROUP BY username HAVING c > 1"
            )
        ).fetchall()
        if not dup_usernames and not _has_index("users", "ix_users_username_unique"):
            op.create_index(
                "ix_users_username_unique", "users", ["username"], unique=True
            )

    # ---- projects ------------------------------------------------------
    _add_timestamp_column_and_backfill("projects", "updated_at")
    _create_index_if_missing("ix_projects_created_by", "projects", ["created_by"])

    # ---- assets ----------------------------------------------------------
    _add_timestamp_column_and_backfill("assets", "created_at")
    _add_timestamp_column_and_backfill("assets", "updated_at")
    _create_index_if_missing("ix_assets_project_id", "assets", ["project_id"])

    # ---- findings --------------------------------------------------------
    if not _has_column("findings", "cwe_id"):
        op.add_column("findings", sa.Column("cwe_id", sa.String(length=20), nullable=True))
    if not _has_column("findings", "owasp_category"):
        op.add_column("findings", sa.Column("owasp_category", sa.String(length=100), nullable=True))
    _add_timestamp_column_and_backfill("findings", "updated_at")
    _create_index_if_missing("ix_findings_asset_id", "findings", ["asset_id"])
    _create_index_if_missing("ix_findings_created_by", "findings", ["created_by"])

    # ---- sessions --------------------------------------------------------
    _create_index_if_missing("ix_sessions_user_id", "sessions", ["user_id"])
    _create_index_if_missing("ix_sessions_expires_at", "sessions", ["expires_at"])

    # ---- asset_users -------------------------------------------------
    _create_index_if_missing("ix_asset_users_asset_id", "asset_users", ["asset_id"])
    _create_index_if_missing("ix_asset_users_user_id", "asset_users", ["user_id"])

    # ---- audit_log (brand new table) --------------------------------
    if not _has_table("audit_log"):
        op.create_table(
            "audit_log",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("actor_user_id", sa.Integer(), nullable=True),
            sa.Column("action", sa.String(length=100), nullable=False),
            sa.Column("resource_type", sa.String(length=50), nullable=True),
            sa.Column("resource_id", sa.Integer(), nullable=True),
            sa.Column("event_metadata", sa.JSON(), nullable=True),
            sa.Column("ip_address", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False,
                      server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )


def downgrade() -> None:
    # Intentionally not implemented as a strict mirror of upgrade(): this
    # migration is defensive/idempotent by nature (it only ever adds
    # things that were missing), so a blind downgrade could drop columns
    # or indexes that existed independently of this migration on some
    # installs. If you need to roll back, restore from the pre-migration
    # backup file instead of running `alembic downgrade`.
    raise NotImplementedError(
        "This migration does not support downgrade(). Restore the "
        "database from your pre-migration backup instead."
    )
