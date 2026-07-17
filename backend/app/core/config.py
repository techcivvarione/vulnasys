"""
Environment-driven application configuration.

All settings are read from environment variables (or a local .env file during
development). Defaults are safe-but-functional for local dev only; every
setting that matters for production security has an explicit production
value documented in backend/.env.example.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "VULNASYS"
    ENVIRONMENT: str = "development"  # development | staging | production
    DEBUG: bool = False

    # Database
    DATABASE_URL: str = "sqlite:///./vulnasys.db"

    # Sessions / cookies
    SESSION_COOKIE_NAME: str = "vulnasys_session"
    SESSION_EXPIRE_MINUTES: int = 30
    COOKIE_SECURE: bool = True     # must be True in any non-local environment
    COOKIE_HTTPONLY: bool = True
    COOKIE_SAMESITE: str = "lax"

    # CSRF
    CSRF_COOKIE_NAME: str = "vulnasys_csrf"
    CSRF_HEADER_NAME: str = "X-CSRF-Token"
    CSRF_ENFORCE: bool = False  # False = log-only mode, True = actually block

    # CORS
    CORS_ORIGINS: str = "http://localhost:3000"

    # Rate limiting
    RATE_LIMIT_LOGIN: str = "10/5minute"
    RATE_LIMIT_PASSWORD: str = "5/5minute"
    RATE_LIMIT_ENFORCE: bool = False  # False = log-only mode, True = actually block

    # Bootstrap admin (used only on first boot, when no users exist yet)
    DEFAULT_ADMIN_EMAIL: str = "admin@civvarione.com"

    # File uploads (Module 4 -- Asset Screenshots/Evidence). Local disk
    # storage, validated extension + size limits enforced at the service
    # layer (app/services/assets/screenshot_service.py,
    # evidence_service.py). Served back out through an authenticated
    # FileResponse endpoint, never a public static mount, so the existing
    # Asset RBAC applies to every download the same as every other read.
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_BYTES: int = 10 * 1024 * 1024  # 10 MB

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"


settings = Settings()

# Backward-compatible module-level names, so any code that still imports
# `from app.core.config import DATABASE_URL` (etc.) keeps working during the
# migration to `settings`. New code should import `settings` directly.
APP_NAME = settings.APP_NAME
DEBUG = settings.DEBUG
DATABASE_URL = settings.DATABASE_URL
SESSION_COOKIE_NAME = settings.SESSION_COOKIE_NAME
SESSION_EXPIRE_MINUTES = settings.SESSION_EXPIRE_MINUTES
COOKIE_SECURE = settings.COOKIE_SECURE
COOKIE_HTTPONLY = settings.COOKIE_HTTPONLY
COOKIE_SAMESITE = settings.COOKIE_SAMESITE
