import json

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.auth.deps import get_current_user
from app.core.csrf import verify_csrf

from app.api.schemas.assets.evidence import (
    AssetEvidenceCreate, AssetEvidenceUpdate, AssetEvidenceOut,
)
from app.services.assets import evidence_service as svc
from app.repositories.assets import core_repository

router = APIRouter(prefix="/assets/{asset_id}/evidence", tags=["asset-evidence"])


def _hydrate(db: Session, rows):
    ids = {r.created_by for r in rows if r.created_by}
    names = core_repository.batch_usernames(db, ids)
    out = []
    for r in rows:
        item = AssetEvidenceOut.model_validate(r)
        item.has_file = bool(r.file_path)
        item.created_by_username = names.get(r.created_by)
        out.append(item)
    return out


@router.get("/", response_model=list[AssetEvidenceOut])
def list_evidence(
    asset_id: int,
    evidence_type: str | None = Query(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = svc.list_evidence(db, asset_id, user, evidence_type=evidence_type)
    return _hydrate(db, rows)


@router.post("/", response_model=AssetEvidenceOut)
def create_text_evidence(
    asset_id: int,
    payload: AssetEvidenceCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    row = svc.create_text_evidence(db, asset_id, payload, user)
    return _hydrate(db, [row])[0]


@router.post("/upload", response_model=AssetEvidenceOut)
def create_file_evidence(
    asset_id: int,
    evidence_type: str = Form(...),
    title: str = Form(...),
    description: str | None = Form(None),
    tags: str | None = Form(None, description="JSON-encoded list of strings"),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    parsed_tags = json.loads(tags) if tags else None
    row = svc.create_file_evidence(
        db, asset_id, user, evidence_type=evidence_type, title=title,
        description=description, tags=parsed_tags, file=file,
    )
    return _hydrate(db, [row])[0]


@router.patch("/{evidence_id}", response_model=AssetEvidenceOut)
def update_evidence(
    asset_id: int,
    evidence_id: int,
    payload: AssetEvidenceUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    row = svc.update_evidence(db, asset_id, evidence_id, payload, user)
    return _hydrate(db, [row])[0]


@router.delete("/{evidence_id}", status_code=204)
def delete_evidence(
    asset_id: int,
    evidence_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    svc.delete_evidence(db, asset_id, evidence_id, user)


@router.get("/{evidence_id}/download")
def download_evidence(
    asset_id: int,
    evidence_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    path, original_filename = svc.get_evidence_file_path(db, asset_id, evidence_id, user)
    return FileResponse(path, filename=original_filename)
