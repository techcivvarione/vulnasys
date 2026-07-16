"""
Rate limiting for auth endpoints, using slowapi (a FastAPI-friendly wrapper
around the `limits` library). Runs in log-only mode until
settings.RATE_LIMIT_ENFORCE is true (always true in production), matching
the audit's rollback strategy: ship the mechanism, verify it doesn't false
positive against real traffic, then flip enforcement on.
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings

limiter = Limiter(
    key_func=get_remote_address,
    enabled=settings.RATE_LIMIT_ENFORCE or settings.is_production,
)
