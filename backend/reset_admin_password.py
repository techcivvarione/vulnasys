#!/usr/bin/env python3
"""
One-time admin password reset.

Finds the user with a given email, sets a new random temporary password on
that row ONLY, forces must_set_password=True so the temporary password must
be rotated on next login, and prints the temporary password to stdout.

No other user is read or written. No schema change. No migration is run.

Usage (from the backend/ directory, same place you'd run uvicorn/alembic):

    python reset_admin_password.py <email>

    # or, to fall back to settings.DEFAULT_ADMIN_EMAIL:
    python reset_admin_password.py

Do not assume the bootstrap default email (settings.DEFAULT_ADMIN_EMAIL) is
the account you actually want to reset -- on any install that predates
Phase 1's bootstrap flow, the real admin account may have been created with
a different email/username. Pass the email explicitly if you're not sure;
`python list_users.py` (read-only) shows what's actually in the database.

Operational notes:
- The printed password is the only output on success. Capture it
  immediately -- it is not stored anywhere in plaintext and is not
  printed again.
- Run this only from a trusted shell with direct access to the
  production database. Whoever can run this script can take over the
  admin account, so treat shell/server access as the actual security
  boundary here -- there is no additional prompt or confirmation by
  design, to keep the script scriptable/non-interactive.
- Avoid running this in a context where stdout is captured into shared
  logs or CI output, since that would leak the temporary password the
  same way any secret in a log would leak.
"""

import sys

from app.core.config import settings
from app.core.security import hash_password, generate_temporary_password
from app.db.session import SessionLocal
from app.models.user import User

# User.role is declared as a string-referenced relationship("Role").
# In the full FastAPI app, app.models.role.Role always ends up imported
# somewhere else in the import graph (auth/router.py, bootstrap.py, etc.)
# before any query runs, so the mapper resolves "Role" successfully.
# This script is a standalone entry point with no such import chain, so
# Role must be imported explicitly here even though it's never used
# directly -- otherwise SQLAlchemy raises
# "expression 'Role' failed to locate a name" the moment the User query
# tries to configure its mapper.
from app.models.role import Role  # noqa: F401


def main() -> int:
    if len(sys.argv) > 2:
        print(
            f"Usage: python {sys.argv[0]} [email]\n"
            "Pass at most one argument: the email of the account to reset. "
            "With no argument, falls back to settings.DEFAULT_ADMIN_EMAIL.",
            file=sys.stderr,
        )
        return 1

    if len(sys.argv) == 2:
        target_email = sys.argv[1].strip().lower()
    else:
        target_email = settings.DEFAULT_ADMIN_EMAIL.strip().lower()
        print(
            f"No email argument given -- defaulting to "
            f"settings.DEFAULT_ADMIN_EMAIL ({target_email!r}). "
            "Run `python list_users.py` first if you're not sure this is "
            "the right account.",
            file=sys.stderr,
        )

    db = SessionLocal()
    try:
        user = (
            db.query(User)
            .filter(User.email == target_email)
            .first()
        )

        if user is None:
            print(
                f"No user found with email {target_email!r}. "
                "No changes were made.",
                file=sys.stderr,
            )
            return 1

        temporary_password = generate_temporary_password()

        user.password_hash = hash_password(temporary_password)
        user.must_set_password = True

        db.commit()

    except Exception as exc:
        db.rollback()
        print(f"Reset failed, no changes were committed: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()

    print(temporary_password)
    return 0


if __name__ == "__main__":
    sys.exit(main())
