"""Business logic for the Evidence tab (explicitly NOT Findings). Two
creation paths per the model's split: `create_text_evidence` for the seven
TEXT_EVIDENCE_TYPES (JSON body, content required) and
`create_file_evidence` for the two FILE_EVIDENCE_TYPES (multipart upload)."""
from __future__ import annotations

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.models.asset_evidence import (
    AssetEvidence,
    ALLOWED_EVIDENCE_TYPES,
    TEXT_EVIDENCE_TYPES,
    FILE_EVIDENCE_TYPES,
)
from app.models.user import User
from app.core.audit import record_audit_event
from app.repositories.assets import evidence_repository as repo
from app.services.assets import access, file_storage


def list_evidence(db: Session, asset_id: int, user: User, evidence_type: str | None = None):
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)
    return repo.list_for_asset(db, asset_id, evidence_type=evidence_type)


def create_text_evidence(db: Session, asset_id: int, payload, user: User) -> AssetEvidence:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)

    if payload.evidence_type not in TEXT_EVIDENCE_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"evidence_type must be one of: {', '.join(sorted(TEXT_EVIDENCE_TYPES))} "
                    "(file/image types use the upload endpoint)",
        )

    row = repo.create(
        db, asset_id=asset_id, evidence_type=payload.evidence_type, title=payload.title,
        description=payload.description, content=payload.content, tags=payload.tags,
        created_by=user.id,
    )
    record_audit_event(
        db, actor_user_id=user.id, action="asset.evidence.create",
        resource_type="asset", resource_id=asset_id,
        metadata={"evidence_id": row.id, "evidence_type": row.evidence_type},
    )
    return row


def create_file_evidence(
    db: Session, asset_id: int, user: User, *,
    evidence_type: str, title: str, description: str | None, tags: list[str] | None,
    file: UploadFile,
) -> AssetEvidence:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)

    if evidence_type not in FILE_EVIDENCE_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"evidence_type must be one of: {', '.join(sorted(FILE_EVIDENCE_TYPES))}",
        )
    if not title or not title.strip():
        raise HTTPException(status_code=400, detail="title must not be blank")

    relative_path, original_filename = file_storage.save_upload(
        file, subdir=f"assets/{asset_id}/evidence",
        allowed_extensions=file_storage.ALLOWED_EVIDENCE_FILE_EXTENSIONS,
    )

    row = repo.create(
        db, asset_id=asset_id, evidence_type=evidence_type, title=title.strip(),
        description=description, file_path=relative_path, original_filename=original_filename,
        tags=tags, created_by=user.id,
    )
    record_audit_event(
        db, actor_user_id=user.id, action="asset.evidence.create",
        resource_type="asset", resource_id=asset_id,
        metadata={"evidence_id": row.id, "evidence_type": row.evidence_type},
    )
    return row


def update_evidence(db: Session, asset_id: int, evidence_id: int, payload, user: User) -> AssetEvidence:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)

    row = repo.get(db, asset_id, evidence_id)
    if not row:
        raise HTTPException(status_code=404, detail="Evidence not found")

    fields = payload.model_dump(exclude_unset=True)
    row = repo.update(db, row, fields)

    if fields:
        record_audit_event(
            db, actor_user_id=user.id, action="asset.evidence.update",
            resource_type="asset", resource_id=asset_id, metadata={"evidence_id": row.id},
        )
    return row


def delete_evidence(db: Session, asset_id: int, evidence_id: int, user: User) -> None:
    access.require_full_access(user)
    access.require_asset_or_404(db, asset_id)

    row = repo.get(db, asset_id, evidence_id)
    if not row:
        raise HTTPException(status_code=404, detail="Evidence not found")

    if row.file_path:
        file_storage.delete_file(row.file_path)

    repo.delete(db, row)
    record_audit_event(
        db, actor_user_id=user.id, action="asset.evidence.delete",
        resource_type="asset", resource_id=asset_id, metadata={"evidence_id": evidence_id},
    )


def get_evidence_file_path(db: Session, asset_id: int, evidence_id: int, user: User):
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)

    row = repo.get(db, asset_id, evidence_id)
    if not row or not row.file_path:
        raise HTTPException(status_code=404, detail="Evidence file not found")

    return file_storage.resolve_path(row.file_path), row.original_filename
