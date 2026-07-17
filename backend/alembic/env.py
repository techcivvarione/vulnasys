import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context

# Make the app package importable
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import settings
from app.db.base import Base

# Import every model so Base.metadata is fully populated for autogenerate.
from app.models import user, role, session, project, asset, asset_user, finding, audit_log  # noqa: F401
from app.models import client, client_contact, client_note, client_tag  # noqa: F401
from app.models import (  # noqa: F401
    project_team_member,
    project_milestone,
    project_checklist_item,
    project_comment,
    project_scope_exception,
)
from app.models import (  # noqa: F401
    asset_technology,
    asset_service,
    asset_endpoint,
    asset_parameter,
    asset_authentication,
    asset_screenshot,
    asset_evidence,
    asset_note,
)

config = context.config
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

if config.config_file_name is not None:
    # disable_existing_loggers=False: fileConfig()'s default of True would
    # silently disable every logger not explicitly listed in alembic.ini's
    # [loggers] section -- including the app's own loggers (e.g.
    # "vulnasys.bootstrap", which logs the one-time bootstrap admin
    # password). That took the password notice down to nothing with no
    # error, so it's worth this comment.
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            # Needed for SQLite: ALTER TABLE support is limited, so Alembic
            # must batch DDL operations (create new table, copy, swap) for
            # anything beyond adding a nullable column.
            render_as_batch=connection.dialect.name == "sqlite",
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
