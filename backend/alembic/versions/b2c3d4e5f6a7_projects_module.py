"""Module 3 -- Projects (Engagements): additive columns on projects +
project_team_members, project_milestones, project_checklist_items,
project_comments, project_scope_exceptions

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-07-16

No existing column is dropped, renamed, or made non-nullable. Every new
`projects` column is nullable or has a server-safe default, so existing
rows (and every existing consumer of the POST/GET /projects/ contract)
are unaffected. Idempotent by the same live-schema-inspection convention
used by the Phase 1 retrofit and Clients migrations.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "b2c3d4e5f6a7"
down_revision: Union[str, None] = "a1b2c3d4e5f6"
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


def upgrade() -> None:
    # ---- projects: additive columns --------------------------------------
    new_columns = [
        ("client_id", sa.Integer(), True),
        ("roe_text", sa.Text(), True),
        ("roe_locked", sa.Boolean(), True),
        ("emergency_contact_name", sa.String(length=150), True),
        ("emergency_contact_phone", sa.String(length=50), True),
        ("methodology_standard", sa.String(length=50), True),
        ("client_signoff_at", sa.DateTime(), True),
        ("client_signoff_by", sa.Integer(), True),
        ("closed_at", sa.DateTime(), True),
        ("closed_by", sa.Integer(), True),
        ("deleted_at", sa.DateTime(), True),
    ]
    for name, col_type, nullable in new_columns:
        if not _has_column("projects", name):
            op.add_column("projects", sa.Column(name, col_type, nullable=nullable))

    # roe_locked needs a real default for existing rows (SQLite can't apply
    # a non-constant default on ADD COLUMN, but a literal boolean is fine to
    # backfill directly).
    if _has_column("projects", "roe_locked"):
        op.execute(sa.text("UPDATE projects SET roe_locked = 0 WHERE roe_locked IS NULL"))

    if not _has_index("ix_projects_client_id", "projects"):
        with op.batch_alter_table("projects", schema=None) as batch_op:
            batch_op.create_index("ix_projects_client_id", ["client_id"], unique=False)
    if not _has_index("ix_projects_deleted_at", "projects"):
        with op.batch_alter_table("projects", schema=None) as batch_op:
            batch_op.create_index("ix_projects_deleted_at", ["deleted_at"], unique=False)

    # ---- project_team_members ---------------------------------------------
    if not _has_table("project_team_members"):
        op.create_table(
            "project_team_members",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("project_id", sa.Integer(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("role_on_project", sa.String(length=20), nullable=False),
            sa.Column("created_by", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("project_id", "user_id", name="uq_project_team_member"),
        )
        with op.batch_alter_table("project_team_members", schema=None) as batch_op:
            batch_op.create_index("ix_project_team_members_project_id", ["project_id"], unique=False)
            batch_op.create_index("ix_project_team_members_user_id", ["user_id"], unique=False)

    # ---- project_milestones ------------------------------------------------
    if not _has_table("project_milestones"):
        op.create_table(
            "project_milestones",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("project_id", sa.Integer(), nullable=False),
            sa.Column("title", sa.String(length=200), nullable=False),
            sa.Column("phase", sa.String(length=20), nullable=False),
            sa.Column("due_date", sa.Date(), nullable=True),
            sa.Column("status", sa.String(length=20), nullable=False),
            sa.Column("created_by", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        with op.batch_alter_table("project_milestones", schema=None) as batch_op:
            batch_op.create_index("ix_project_milestones_project_id", ["project_id"], unique=False)

    # ---- project_checklist_items -------------------------------------------
    if not _has_table("project_checklist_items"):
        op.create_table(
            "project_checklist_items",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("project_id", sa.Integer(), nullable=False),
            sa.Column("category", sa.String(length=150), nullable=False),
            sa.Column("item_text", sa.String(length=300), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("linked_finding_id", sa.Integer(), nullable=True),
            sa.Column("created_by", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["linked_finding_id"], ["findings.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        with op.batch_alter_table("project_checklist_items", schema=None) as batch_op:
            batch_op.create_index("ix_project_checklist_items_project_id", ["project_id"], unique=False)
            batch_op.create_index("ix_project_checklist_items_linked_finding_id", ["linked_finding_id"], unique=False)

    # ---- project_comments ---------------------------------------------------
    if not _has_table("project_comments"):
        op.create_table(
            "project_comments",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("project_id", sa.Integer(), nullable=False),
            sa.Column("parent_comment_id", sa.Integer(), nullable=True),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column("is_client_visible", sa.Boolean(), nullable=False),
            sa.Column("resolved_at", sa.DateTime(), nullable=True),
            sa.Column("resolved_by", sa.Integer(), nullable=True),
            sa.Column("created_by", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["parent_comment_id"], ["project_comments.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["resolved_by"], ["users.id"]),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        with op.batch_alter_table("project_comments", schema=None) as batch_op:
            batch_op.create_index("ix_project_comments_project_id", ["project_id"], unique=False)
            batch_op.create_index("ix_project_comments_parent_comment_id", ["parent_comment_id"], unique=False)

    # ---- project_scope_exceptions -------------------------------------------
    if not _has_table("project_scope_exceptions"):
        op.create_table(
            "project_scope_exceptions",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("project_id", sa.Integer(), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("created_by", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        with op.batch_alter_table("project_scope_exceptions", schema=None) as batch_op:
            batch_op.create_index("ix_project_scope_exceptions_project_id", ["project_id"], unique=False)


def downgrade() -> None:
    op.drop_table("project_scope_exceptions")
    op.drop_table("project_comments")
    op.drop_table("project_checklist_items")
    op.drop_table("project_milestones")
    op.drop_table("project_team_members")

    with op.batch_alter_table("projects", schema=None) as batch_op:
        batch_op.drop_index("ix_projects_deleted_at")
        batch_op.drop_index("ix_projects_client_id")
        for col in (
            "deleted_at",
            "closed_by",
            "closed_at",
            "client_signoff_by",
            "client_signoff_at",
            "methodology_standard",
            "emergency_contact_phone",
            "emergency_contact_name",
            "roe_locked",
            "roe_text",
            "client_id",
        ):
            batch_op.drop_column(col)
