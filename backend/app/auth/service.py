from datetime import datetime
from sqlalchemy.orm import Session as DBSession
from app.models.user import User
from app.models.session import Session
from app.core.security import verify_password
from app.core.session import generate_session_id, expiry_time

def authenticate_user(db: DBSession, username: str, password: str):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user

def create_session(db: DBSession, user_id: int):
    session_id = generate_session_id()
    now = datetime.utcnow()

    session = Session(
        id=session_id,
        user_id=user_id,
        created_at=now,
        last_activity=now,
        expires_at=expiry_time()
    )

    db.add(session)
    db.commit()
    return session_id

def delete_session(db: DBSession, session_id: str):
    db.query(Session).filter(Session.id == session_id).delete()
    db.commit()