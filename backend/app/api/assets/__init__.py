"""
Module 4 (Assets) router package. Replaces the old single-file
app/api/assets.py -- app/main.py's `from app.api.assets import router as
assets_router` import continues to resolve unchanged because this
package's __init__ re-exports a combined `router`, exactly like the
Clients/Projects packages already do.

Each sub-router is a thin HTTP-only wrapper; all business logic and RBAC
live in app/services/assets/*.
"""
from fastapi import APIRouter

from app.api.assets.core import router as core_router
from app.api.assets.technologies import router as technologies_router
from app.api.assets.services import router as services_router
from app.api.assets.endpoints import router as endpoints_router
from app.api.assets.parameters import router as parameters_router
from app.api.assets.authentication import router as authentication_router
from app.api.assets.screenshots import router as screenshots_router
from app.api.assets.evidence import router as evidence_router
from app.api.assets.notes import router as notes_router
from app.api.assets.timeline import router as timeline_router
from app.api.assets.risk import router as risk_router
from app.api.assets.findings import router as findings_router

router = APIRouter()
router.include_router(core_router)
router.include_router(technologies_router)
router.include_router(services_router)
router.include_router(endpoints_router)
router.include_router(parameters_router)
router.include_router(authentication_router)
router.include_router(screenshots_router)
router.include_router(evidence_router)
router.include_router(notes_router)
router.include_router(timeline_router)
router.include_router(risk_router)
router.include_router(findings_router)
