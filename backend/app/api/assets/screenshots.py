import json

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.auth.deps import get_current_user
from app.core.csrf import verify_csrf

from app.api.schemas.assets.screenshot import AssetScreenshotUpdate, AssetScreenshotOut
from app.services.assets import screenshot_service as svc
from app.repositories.assets import core_repository

router = APIRouter(prefix="/assets/{asset_id}/screenshots", tags=["asset-screenshots"])


def _hydrate_username(db: Session, rows):
    ids = {r.uploaded_by for r in rows if r.uploaded_by}
    names = core_repository.batch_usernames(db, ids)
    out = []
    for r in rows:
        item = AssetScreenshotOut.model_validate(r)
        item.uploaded_by_username = names.get(r.uploaded_by)
        out.append(item)
    return out


@router.get("/", response_model=list[AssetScreenshotOut])
def list_screenshots(
    asset_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = svc.list_screenshots(db, asset_id, user)
    return _hydrate_username(db, rows)


@router.post("/", response_model=AssetScreenshotOut)
def upload_screenshot(
    asset_id: int,
    file: UploadFile = File(...),
    caption: str | None = Form(None),
    tags: str | None = Form(None, description="JSON-encoded list of strings"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    parsed_tags = json.loads(tags) if tags else None
    row = svc.create_screenshot(db, asset_id, user, file=file, caption=caption, tags=parsed_tags)
    return _hydrate_username(db, [row])[0]


@router.patch("/{screenshot_id}", response_model=AssetScreenshotOut)
def update_screenshot(
    asset_id: int,
    screenshot_id: int,
    payload: AssetScreenshotUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    row = svc.update_screenshot(db, asset_id, screenshot_id, payload, user)
    return _hydrate_username(db, [row])[0]


@router.delete("/{screenshot_id}", status_code=204)
def delete_screenshot(
    asset_id: int,
    screenshot_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    svc.delete_screenshot(db, asset_id, screenshot_id, user)


@router.get("/{screenshot_id}/download")
def download_screenshot(
    asset_id: int,
    screenshot_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    path, original_filename = svc.get_screenshot_file_path(db, asset_id, screenshot_id, user)
    return FileResponse(path, filename=original_filename)
