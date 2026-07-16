import secrets

from passlib.context import CryptContext
from passlib.exc import UnknownHashError

pwd_context = CryptContext(
    schemes=["argon2"],
    deprecated="auto"
)

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(password: str, hashed: str) -> bool:
    if not hashed:
        return False

    try:
        return pwd_context.verify(password, hashed)
    except (TypeError, ValueError, UnknownHashError):
        return False


def generate_temporary_password() -> str:
    """
    Generates a random, high-entropy one-time password used for the
    bootstrap admin account (and, in future, invited users). Never
    hardcode a default credential -- see audit Section 6.1 / 17.1.
    """
    return secrets.token_urlsafe(18)
