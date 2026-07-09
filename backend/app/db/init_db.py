from app.db.session import engine
from app.db.base import Base
from app.db.bootstrap import ensure_default_admin
from app.models import (
    user,
    role,
    session,
    project,
    asset,
    asset_user,
    finding,
)

def init_db():
    Base.metadata.create_all(bind=engine)
    from app.db.session import SessionLocal

    db = SessionLocal()
    try:
        ensure_default_admin(db)
    finally:
        db.close()
