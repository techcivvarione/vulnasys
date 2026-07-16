"""
Programmatic Alembic migration runner, invoked on application startup.

Fix (audit Section 2.3 / 5.1 / 17.2): schema creation used to be
`Base.metadata.create_all()`, which has no concept of incremental changes,
no rollback, and silently diverges from what's actually been applied in any
environment that isn't wiped and recreated. Alembic is now the single
source of truth for schema state; running `alembic upgrade head` here on
every boot is idempotent (a no-op once already at head) and matches the
audit's stated risk mitigation: "run migrations automatically on container
start" rather than relying on someone to remember a manual step.
"""

from pathlib import Path

from alembic import command
from alembic.config import Config


def run_migrations() -> None:
    backend_dir = Path(__file__).resolve().parents[2]
    alembic_ini = backend_dir / "alembic.ini"

    cfg = Config(str(alembic_ini))
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))

    command.upgrade(cfg, "head")
