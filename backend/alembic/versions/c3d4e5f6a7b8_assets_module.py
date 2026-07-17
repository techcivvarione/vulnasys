"""Module 4 -- Assets: additive columns on assets + asset_technologies,
asset_services, asset_endpoints, asset_parameters, asset_authentication,
asset_screenshots, asset_evidence, asset_notes

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-07-16

No existing column is dropped, renamed, or made non-nullable. Every new
`assets` column is defaulted, so existing rows and the existing
POST/GET /assets/ contract are unaffected. Idempotent by the same
live-schema-inspection convention used by every prior migration in this
project.

Rollback strategy: `downgrade()` drops the 8 new tables (in FK-dependency
order) and the 3 new `assets` columns. Since none of the new columns are
referenced by any Phase 1-3 code path, downgrading is safe at any time
Module 4 hasn't shipped to users yet; once Module 4 data exists in
production, downgrading is destructive (it deletes that data) -- the
standard tradeoff for a purely additive schema, documented here rather
than adding a data-preserving downgrade path that nothing in this
codebase's release process currently needs.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "c3d4e5f6a7b8"
down_revision: Union[str, None] = "b2c3d4e5f6a7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _insp():
    return inspect(op.get_bind())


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
    # ---- assets: additive columns ------------------------------------
    if not _has_column("assets", "business_criticality"):
        op.add_column("assets", sa.Column("business_criticality", sa.String(length=20), nullable=True))
        op.execute(sa.text("UPDATE assets SET business_criticality = 'Medium' WHERE business_criticality IS NULL"))
    if not _has_column("assets", "owner_id"):
        op.add_column("assets", sa.Column("owner_id", sa.Integer(), nullable=True))
    if not _has_column("assets", "status"):
        op.add_column("assets", sa.Column("status", sa.String(length=20), nullable=True))
        op.execute(sa.text("UPDATE assets SET status = 'Active' WHERE status IS NULL"))

    if not _has_index("ix_assets_owner_id", "assets"):
        with op.batch_alter_table("assets", schema=None) as batch_op:
            batch_op.create_index("ix_assets_owner_id", ["owner_id"], unique=False)

    # ---- asset_technologies --------------------------------------------
    if not _has_table("asset_technologies"):
        op.create_table(
            "asset_technologies",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("asset_id", sa.Integer(), nullable=False),
            sa.Column("name", sa.String(length=150), nullable=False),
            sa.Column("version", sa.String(length=50), nullable=True),
            sa.Column("vendor", sa.String(length=150), nullable=True),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("created_by", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        with op.batch_alter_table("asset_technologies", schema=None) as batch_op:
            batch_op.create_index("ix_asset_technologies_asset_id", ["asset_id"], unique=False)

    # ---- asset_services --------------------------------------------------
    if not _has_table("asset_services"):
        op.create_table(
            "asset_services",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("asset_id", sa.Integer(), nullable=False),
            sa.Column("service_type", sa.String(length=20), nullable=False),
            sa.Column("port", sa.Integer(), nullable=True),
            sa.Column("protocol", sa.String(length=10), nullable=True),
            sa.Column("state", sa.String(length=20), nullable=False),
            sa.Column("banner", sa.Text(), nullable=True),
            sa.Column("version", sa.String(length=50), nullable=True),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("created_by", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        with op.batch_alter_table("asset_services", schema=None) as batch_op:
            batch_op.create_index("ix_asset_services_asset_id", ["asset_id"], unique=False)

    # ---- asset_endpoints ---------------------------------------------------
    if not _has_table("asset_endpoints"):
        op.create_table(
            "asset_endpoints",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("asset_id", sa.Integer(), nullable=False),
            sa.Column("url", sa.String(length=500), nullable=False),
            sa.Column("method", sa.String(length=10), nullable=False),
            sa.Column("auth_required", sa.Boolean(), nullable=False),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("tags", sa.JSON(), nullable=True),
            sa.Column("status", sa.String(length=20), nullable=False),
            sa.Column("created_by", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        with op.batch_alter_table("asset_endpoints", schema=None) as batch_op:
            batch_op.create_index("ix_asset_endpoints_asset_id", ["asset_id"], unique=False)

    # ---- asset_parameters ---------------------------------------------------
    if not _has_table("asset_parameters"):
        op.create_table(
            "asset_parameters",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("endpoint_id", sa.Integer(), nullable=False),
            sa.Column("name", sa.String(length=150), nullable=False),
            sa.Column("location", sa.String(length=20), nullable=False),
            sa.Column("param_type", sa.String(length=50), nullable=True),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("created_by", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["endpoint_id"], ["asset_endpoints.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        with op.batch_alter_table("asset_parameters", schema=None) as batch_op:
            batch_op.create_index("ix_asset_parameters_endpoint_id", ["endpoint_id"], unique=False)

    # ---- asset_authentication -----------------------------------------------
    if not _has_table("asset_authentication"):
        op.create_table(
            "asset_authentication",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("asset_id", sa.Integer(), nullable=False),
            sa.Column("login_url", sa.String(length=500), nullable=True),
            sa.Column("auth_type", sa.String(length=20), nullable=False),
            sa.Column("roles", sa.JSON(), nullable=True),
            sa.Column("test_accounts", sa.JSON(), nullable=True),
            sa.Column("mfa_enabled", sa.Boolean(), nullable=False),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("created_by", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        with op.batch_alter_table("asset_authentication", schema=None) as batch_op:
            batch_op.create_index("ix_asset_authentication_asset_id", ["asset_id"], unique=False)

    # ---- asset_screenshots ---------------------------------------------------
    if not _has_table("asset_screenshots"):
        op.create_table(
            "asset_screenshots",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("asset_id", sa.Integer(), nullable=False),
            sa.Column("file_path", sa.String(length=500), nullable=False),
            sa.Column("original_filename", sa.String(length=255), nullable=False),
            sa.Column("caption", sa.String(length=300), nullable=True),
            sa.Column("tags", sa.JSON(), nullable=True),
            sa.Column("uploaded_by", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("deleted_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["uploaded_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        with op.batch_alter_table("asset_screenshots", schema=None) as batch_op:
            batch_op.create_index("ix_asset_screenshots_asset_id", ["asset_id"], unique=False)
            batch_op.create_index("ix_asset_screenshots_deleted_at", ["deleted_at"], unique=False)

    # ---- asset_evidence ---------------------------------------------------
    if not _has_table("asset_evidence"):
        op.create_table(
            "asset_evidence",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("asset_id", sa.Integer(), nullable=False),
            sa.Column("evidence_type", sa.String(length=20), nullable=False),
            sa.Column("title", sa.String(length=200), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("content", sa.Text(), nullable=True),
            sa.Column("file_path", sa.String(length=500), nullable=True),
            sa.Column("original_filename", sa.String(length=255), nullable=True),
            sa.Column("tags", sa.JSON(), nullable=True),
            sa.Column("created_by", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        with op.batch_alter_table("asset_evidence", schema=None) as batch_op:
            batch_op.create_index("ix_asset_evidence_asset_id", ["asset_id"], unique=False)

    # ---- asset_notes ---------------------------------------------------------
    if not _has_table("asset_notes"):
        op.create_table(
            "asset_notes",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("asset_id", sa.Integer(), nullable=False),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column("tags", sa.JSON(), nullable=True),
            sa.Column("mentioned_user_ids", sa.JSON(), nullable=True),
            sa.Column("created_by", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.Column("deleted_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        with op.batch_alter_table("asset_notes", schema=None) as batch_op:
            batch_op.create_index("ix_asset_notes_asset_id", ["asset_id"], unique=False)
            batch_op.create_index("ix_asset_notes_deleted_at", ["deleted_at"], unique=False)


def downgrade() -> None:
    op.drop_table("asset_notes")
    op.drop_table("asset_evidence")
    op.drop_table("asset_screenshots")
    op.drop_table("asset_authentication")
    op.drop_table("asset_parameters")
    op.drop_table("asset_endpoints")
    op.drop_table("asset_services")
    op.drop_table("asset_technologies")

    with op.batch_alter_table("assets", schema=None) as batch_op:
        batch_op.drop_index("ix_assets_owner_id")
        batch_op.drop_column("status")
        batch_op.drop_column("owner_id")
        batch_op.drop_column("business_criticality")
