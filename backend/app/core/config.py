from datetime import timedelta

APP_NAME = "VULNASYS"
DEBUG = True

DATABASE_URL = "sqlite:///./vulnasys.db"

SESSION_COOKIE_NAME = "vulnasys_session"
SESSION_EXPIRE_MINUTES = 30

COOKIE_SECURE = False   # True only in HTTPS
COOKIE_HTTPONLY = True
COOKIE_SAMESITE = "lax"