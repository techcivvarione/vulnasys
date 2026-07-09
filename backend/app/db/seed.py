from app.db.bootstrap import ensure_default_admin, ensure_default_roles
from app.db.session import SessionLocal


def seed():
    db = SessionLocal()
    try:
        ensure_default_roles(db)
        ensure_default_admin(db)
        print("Database seeded successfully")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
