from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.init_db import init_db
from app.auth.router import router as auth_router
from app.api.health import router as health_router
from app.api.dashboard import router as dashboard_router
from app.api.projects import router as projects_router
from app.api.assets import router as assets_router
from app.api.findings import router as findings_router

app = FastAPI(title="VULNASYS")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()

app.include_router(auth_router)
app.include_router(health_router)
app.include_router(dashboard_router)
app.include_router(projects_router)
app.include_router(assets_router)
app.include_router(findings_router)