"""
Shared local-disk file storage helpers for Screenshots and Evidence
(file/image types). First real upload implementation in this codebase --
no existing pattern to follow, so this establishes the convention:

- Files are written under `settings.UPLOAD_DIR/<subdir>/<uuid><ext>`, never
  under the client-supplied original filename (avoids path traversal and
  collisions). The original filename is preserved separately in the DB row
  for display/download purposes only.
- Extension allowlist + `settings.MAX_UPLOAD_SIZE_BYTES` are enforced here,
  read in a streamed chunk loop so an oversized upload is rejected without
  buffering the whole thing in memory first.
- Downloads are never served from a public static mount -- callers resolve
  the stored relative path back to an absolute path via `resolve_path`
  and stream it out through an authenticated FileResponse endpoint, so the
  existing Asset RBAC (require_asset_access) applies to every download the
  same as any other read.
"""
from __future__ import annotations

import os
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.core.config import settings

ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
ALLOWED_EVIDENCE_FILE_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp",
    ".txt", ".log", ".json", ".xml", ".html", ".pcap", ".zip", ".pdf",
}


def _upload_root() -> Path:
    root = Path(settings.UPLOAD_DIR).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def save_upload(file: UploadFile, subdir: str, allowed_extensions: set[str]) -> tuple[str, str]:
    """Validates and streams `file` to disk. Returns (relative_path,
    original_filename). Raises HTTPException(400) on invalid extension or
    oversized content."""
    original_filename = file.filename or "upload"
    ext = Path(original_filename).suffix.lower()
    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file extension '{ext}'. Allowed: {', '.join(sorted(allowed_extensions))}",
        )

    root = _upload_root()
    target_dir = root / subdir
    target_dir.mkdir(parents=True, exist_ok=True)

    stored_name = f"{uuid.uuid4().hex}{ext}"
    target_path = target_dir / stored_name
    relative_path = os.path.join(subdir, stored_name)

    max_bytes = settings.MAX_UPLOAD_SIZE_BYTES
    written = 0
    chunk_size = 1024 * 1024
    try:
        with open(target_path, "wb") as out:
            while True:
                chunk = file.file.read(chunk_size)
                if not chunk:
                    break
                written += len(chunk)
                if written > max_bytes:
                    out.close()
                    target_path.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=400,
                        detail=f"File exceeds maximum upload size of {max_bytes} bytes",
                    )
                out.write(chunk)
    finally:
        file.file.close()

    if written == 0:
        target_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    return relative_path, original_filename


def resolve_path(relative_path: str) -> Path:
    """Resolves a stored relative path back to an absolute path, guarding
    against traversal outside UPLOAD_DIR."""
    root = _upload_root()
    candidate = (root / relative_path).resolve()
    if root not in candidate.parents and candidate != root:
        raise HTTPException(status_code=400, detail="Invalid file path")
    if not candidate.is_file():
        raise HTTPException(status_code=404, detail="File not found on disk")
    return candidate


def delete_file(relative_path: str) -> None:
    try:
        path = resolve_path(relative_path)
        path.unlink(missing_ok=True)
    except HTTPException:
        pass
