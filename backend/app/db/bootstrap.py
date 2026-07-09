from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.role import Role
from app.models.user import User

DEFAULT_ADMIN_EMAIL = "admin@civvarione.com"
DEFAULT_ADMIN_PASSWORD = "Admin@123"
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
    email: str = DEFAULT_ADMIN_EMAIL,
    password: str = DEFAULT_ADMIN_PASSWORD,
    role_name: str = DEFAULT_ADMIN_ROLE,
) -> User | None:
    roles = ensure_default_roles(db)

    if users_exist(db):
        return None

    normalized_email = email.strip().lower()
    admin_role = roles[role_name]

    admin_user = User(
        username=normalized_email,
        email=normalized_email,
        password_hash=hash_password(password),
        role_id=admin_role.id,
        must_set_password=False,
    )
    db.add(admin_user)
    db.commit()
    db.refresh(admin_user)
    return admin_user
