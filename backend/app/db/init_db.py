from app.db.migrate import run_migrations
from app.db.bootstrap import ensure_default_admin

def init_db():
    # Schema is now owned entirely by Alembic (audit Section 2.3 / 17.2).
    run_migrations()

    from app.db.session import SessionLocal

    db = SessionLocal()
    try:
        ensure_default_admin(db)
    finally:
        db.close()
