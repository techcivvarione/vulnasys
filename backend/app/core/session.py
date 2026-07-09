import secrets
from datetime import datetime, timedelta
from app.core.config import SESSION_EXPIRE_MINUTES

def generate_session_id() -> str:
    return secrets.token_hex(32)

def expiry_time() -> datetime:
    return datetime.utcnow() + timedelta(minutes=SESSION_EXPIRE_MINUTES)