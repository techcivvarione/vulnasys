import logging

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password, generate_temporary_password
from app.models.role import Role
from app.models.user import User

logger = logging.getLogger("vulnasys.bootstrap")

DEFAULT_ADMIN_ROLE = "Admin"
DEFAULT_ROLE_NAMES = (
    "Admin",
    "Team Lead",
    "Analyst",
    "Project Manager",
)


def ensure_default_roles(db: Session) -> dict[str, Role]:
    for role_name in DEFAULT_ROLE_NAMES:
        role = (
            db.query(Role)
            .filter(func.lower(Role.name) == role_name.lower())
            .first()
        )
        if not role:
            db.add(Role(name=role_name))

    db.commit()

    return {
        role_name: (
            db.query(Role)
            .filter(func.lower(Role.name) == role_name.lower())
            .first()
        )
        for role_name in DEFAULT_ROLE_NAMES
    }


def users_exist(db: Session) -> bool:
    return db.query(User.id).first() is not None


def find_role_case_insensitive(db: Session, role_name: str) -> Role | None:
    return (
        db.query(Role)
        .filter(func.lower(Role.name) == role_name.lower())
        .first()
    )


def ensure_default_admin(
    db: Session,
    *,
    email: str = None,
    role_name: str = DEFAULT_ADMIN_ROLE,
) -> User | None:
    """
    Creates the first (bootstrap) admin account on a fresh database.

    Fix (audit Section 6.1 / 17.1): no more hardcoded password shipped in
    source. A random one-time password is generated at first boot, printed
    once to the server log, and the account is forced through the
    set-password flow before it can be used for anything else.
    """
    roles = ensure_default_roles(db)

    if users_exist(db):
        return None

    normalized_email = (email or settings.DEFAULT_ADMIN_EMAIL).strip().lower()
    admin_role = roles[role_name]

    temporary_password = generate_temporary_password()

    admin_user = User(
        username=normalized_email,
        email=normalized_email,
        password_hash=hash_password(temporary_password),
        role_id=admin_role.id,
        must_set_password=True,
    )
    db.add(admin_user)
    db.commit()
    db.refresh(admin_user)

    # Printed once, at boot, to the server's own log -- never persisted to
    # the database or returned over the network. Whoever controls the
    # server process is the only party who sees this.
    logger.warning(
        "=" * 70 + "\n"
        "VULNASYS bootstrap admin account created.\n"
        "  Email:                %s\n"
        "  Temporary password:   %s\n"
        "This password is shown ONLY here, ONLY once. Log in and you will\n"
        "be required to set a new password immediately.\n" + "=" * 70,
        normalized_email,
        temporary_password,
    )

    return admin_user
