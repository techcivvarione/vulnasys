"""Module 2 -- Clients: clients, client_contacts, client_notes, client_tags

Revision ID: a1b2c3d4e5f6
Revises: e1a2b3c4d5e6
Create Date: 2026-07-16

Purely additive: four brand-new tables, no existing table/column touched.
Idempotent by the same convention as the Phase 1 retrofit migration --
checks the live schema before creating anything, so it's safe to run
against both a fresh DB (nothing exists yet) and against a DB where these
tables may already exist for some other reason.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, None] = "e1a2b3c4d5e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(name: str) -> bool:
    bind = op.get_bind()
    return name in inspect(bind).get_table_names()


def upgrade() -> None:
    if not _has_table("clients"):
        op.create_table(
            "clients",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("name", sa.String(length=200), nullable=False),
            sa.Column("industry", sa.String(length=100), nullable=True),
            sa.Column("status", sa.String(length=20), nullable=False),
            sa.Column("account_owner_id", sa.Integer(), nullable=True),
            sa.Column("created_by", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.Column("deleted_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["account_owner_id"], ["users.id"]),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("name"),
        )
        with op.batch_alter_table("clients", schema=None) as batch_op:
            batch_op.create_index("ix_clients_name", ["name"], unique=False)
            batch_op.create_index("ix_clients_industry", ["industry"], unique=False)
            batch_op.create_index("ix_clients_status", ["status"], unique=False)
            batch_op.create_index("ix_clients_account_owner_id", ["account_owner_id"], unique=False)
            batch_op.create_index("ix_clients_created_by", ["created_by"], unique=False)
            batch_op.create_index("ix_clients_deleted_at", ["deleted_at"], unique=False)

    if not _has_table("client_contacts"):
        op.create_table(
            "client_contacts",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("client_id", sa.Integer(), nullable=False),
            sa.Column("name", sa.String(length=150), nullable=False),
            sa.Column("email", sa.String(length=255), nullable=True),
            sa.Column("phone", sa.String(length=50), nullable=True),
            sa.Column("role_type", sa.String(length=20), nullable=True),
            sa.Column("created_by", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["client_id"], ["clients.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        with op.batch_alter_table("client_contacts", schema=None) as batch_op:
            batch_op.create_index("ix_client_contacts_client_id", ["client_id"], unique=False)

    if not _has_table("client_notes"):
        op.create_table(
            "client_notes",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("client_id", sa.Integer(), nullable=False),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column("created_by", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["client_id"], ["clients.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        with op.batch_alter_table("client_notes", schema=None) as batch_op:
            batch_op.create_index("ix_client_notes_client_id", ["client_id"], unique=False)

    if not _has_table("client_tags"):
        op.create_table(
            "client_tags",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("client_id", sa.Integer(), nullable=False),
            sa.Column("tag", sa.String(length=50), nullable=False),
            sa.Column("created_by", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["client_id"], ["clients.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("client_id", "tag", name="uq_client_tag"),
        )
        with op.batch_alter_table("client_tags", schema=None) as batch_op:
            batch_op.create_index("ix_client_tags_client_id", ["client_id"], unique=False)


def downgrade() -> None:
    op.drop_table("client_tags")
    op.drop_table("client_notes")
    op.drop_table("client_contacts")
    op.drop_table("clients")
