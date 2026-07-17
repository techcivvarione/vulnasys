"""Business logic for the Screenshots tab. There is no
AssetScreenshotCreate schema (see app/api/schemas/assets/screenshot.py) --
creation is always multipart (file + caption + tags), so the router passes
those fields through directly rather than a JSON body."""
from __future__ import annotations

from datetime import datetime

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.models.asset_screenshot import AssetScreenshot
from app.models.user import User
from app.core.audit import record_audit_event
from app.repositories.assets import screenshot_repository as repo
from app.services.assets import access, file_storage


def list_screenshots(db: Session, asset_id: int, user: User) -> list[AssetScreenshot]:
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)
    return repo.list_for_asset(db, asset_id)


def create_screenshot(
    db: Session, asset_id: int, user: User, *,
    file: UploadFile, caption: str | None, tags: list[str] | None,
) -> AssetScreenshot:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)

    relative_path, original_filename = file_storage.save_upload(
        file, subdir=f"assets/{asset_id}/screenshots",
        allowed_extensions=file_storage.ALLOWED_IMAGE_EXTENSIONS,
    )

    row = repo.create(
        db, asset_id=asset_id, file_path=relative_path, original_filename=original_filename,
        caption=caption, tags=tags, uploaded_by=user.id,
    )
    record_audit_event(
        db, actor_user_id=user.id, action="asset.screenshot.create",
        resource_type="asset", resource_id=asset_id, metadata={"screenshot_id": row.id},
    )
    return row


def update_screenshot(db: Session, asset_id: int, screenshot_id: int, payload, user: User) -> AssetScreenshot:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)

    row = repo.get(db, asset_id, screenshot_id)
    if not row or row.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Screenshot not found")

    fields = payload.model_dump(exclude_unset=True)
    row = repo.update(db, row, fields)

    if fields:
        record_audit_event(
            db, actor_user_id=user.id, action="asset.screenshot.update",
            resource_type="asset", resource_id=asset_id, metadata={"screenshot_id": row.id},
        )
    return row


def delete_screenshot(db: Session, asset_id: int, screenshot_id: int, user: User) -> None:
    """Soft delete only -- the underlying file is left on disk (matching
    the soft-delete convention used elsewhere; a hard purge job is out of
    scope for this module)."""
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)

    row = repo.get(db, asset_id, screenshot_id)
    if not row or row.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Screenshot not found")

    repo.update(db, row, {"deleted_at": datetime.utcnow()})
    record_audit_event(
        db, actor_user_id=user.id, action="asset.screenshot.delete",
        resource_type="asset", resource_id=asset_id, metadata={"screenshot_id": screenshot_id},
    )


def get_screenshot_file_path(db: Session, asset_id: int, screenshot_id: int, user: User):
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)

    row = repo.get(db, asset_id, screenshot_id)
    if not row or row.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Screenshot not found")

    return file_storage.resolve_path(row.file_path), row.original_filename
