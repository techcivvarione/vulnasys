from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.core.logging import configure_logging
from app.core.rate_limit import limiter
from app.db.init_db import init_db
from app.auth.router import router as auth_router
from app.api.health import router as health_router
from app.api.dashboard import router as dashboard_router
from app.api.projects import router as projects_router
from app.api.assets import router as assets_router
from app.api.findings import router as findings_router
from app.api.clients import router as clients_router

# Must run before init_db(), which is where the bootstrap admin's one-time
# password gets logged -- without this, that log line goes nowhere.
configure_logging()

app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count"],
)

init_db()

app.include_router(auth_router)
app.include_router(health_router)
app.include_router(dashboard_router)
app.include_router(projects_router)
app.include_router(assets_router)
app.include_router(findings_router)
app.include_router(clients_router)
