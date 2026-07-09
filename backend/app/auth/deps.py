from fastapi import Depends, Request, HTTPException
from sqlalchemy.orm import Session as DBSession
from datetime import datetime

from app.db.session import SessionLocal
from app.models.session import Session as UserSession
from app.models.user import User

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user(request: Request, db: DBSession = Depends(get_db)) -> User:
    session_id = request.cookies.get("vulnasys_session")
    if not session_id:
        raise HTTPException(status_code=401, detail="Not authenticated")

    session = (
        db.query(UserSession)
        .filter(UserSession.id == session_id)
        .first()
    )

    if not session or session.expires_at < datetime.utcnow():
        raise HTTPException(status_code=401, detail="Session expired")

    session.last_activity = datetime.utcnow()
    db.commit()

    user = db.query(User).filter(User.id == session.user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return user


def get_optional_current_user(
    request: Request,
    db: DBSession = Depends(get_db),
) -> User | None:
    session_id = request.cookies.get("vulnasys_session")
    if not session_id:
        return None

    session = (
        db.query(UserSession)
        .filter(UserSession.id == session_id)
        .first()
    )
    if not session or session.expires_at < datetime.utcnow():
        return None

    session.last_activity = datetime.utcnow()
    db.commit()

    return db.query(User).filter(User.id == session.user_id).first()
