"""Business logic for the Notes tab. @mentions are parsed server-side
against real usernames (never trusted from the client); edit history is
reconstructed from audit_log rather than a separate revision table -- see
app/models/asset_note.py's docstring for the full rationale."""
from __future__ import annotations

import re
from datetime import datetime

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.asset_note import AssetNote
from app.models.user import User
from app.core.audit import record_audit_event
from app.repositories.assets import note_repository as repo
from app.services.assets import access

# Usernames in this codebase are, by established convention, full email
# addresses (see app/db/bootstrap.py: `username=normalized_email`), so the
# mention token itself can legitimately contain another "@" and dots
# (e.g. "@jdoe@civvarione.com"). A character-class regex that excludes "@"
# would truncate every real mention at the embedded "@" and never match.
# Instead: capture the whole non-whitespace run after "@", strip trailing
# sentence punctuation a user would naturally type after a mention, and
# only keep tokens that match a real username exactly.
_MENTION_RE = re.compile(r"@(\S+)")
_TRAILING_PUNCTUATION = ".,!?;:)]}\"'"


def _parse_mentions(db: Session, body: str) -> list[int]:
    candidates = {
        token
        for raw in _MENTION_RE.findall(body)
        if (token := raw.rstrip(_TRAILING_PUNCTUATION))
    }
    if not candidates:
        return []
    users = db.query(User).filter(User.username.in_(candidates)).all()
    return [u.id for u in users]


def list_notes(db: Session, asset_id: int, user: User) -> list[AssetNote]:
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)
    return repo.list_for_asset(db, asset_id)


def create_note(db: Session, asset_id: int, payload, user: User) -> AssetNote:
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)

    mentioned_user_ids = _parse_mentions(db, payload.body)
    row = repo.create(
        db, asset_id=asset_id, body=payload.body, tags=payload.tags,
        mentioned_user_ids=mentioned_user_ids or None, created_by=user.id,
    )
    record_audit_event(
        db, actor_user_id=user.id, action="asset.note.create",
        resource_type="asset", resource_id=asset_id, metadata={"note_id": row.id},
    )
    return row


def update_note(db: Session, asset_id: int, note_id: int, payload, user: User) -> AssetNote:
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)

    row = repo.get(db, asset_id, note_id)
    if not row or row.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Note not found")

    # Author or full-access role may edit (comment authorship convention
    # elsewhere in this codebase); everyone else is read-only.
    if row.created_by != user.id and not access.is_full_access(user):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    previous_body = row.body
    fields = {"body": payload.body, "tags": payload.tags}
    fields["mentioned_user_ids"] = _parse_mentions(db, payload.body) or None

    row = repo.update(db, row, fields)

    record_audit_event(
        db, actor_user_id=user.id, action="asset.note.update",
        resource_type="asset", resource_id=asset_id,
        metadata={"note_id": row.id, "previous_body": previous_body},
    )
    return row


def delete_note(db: Session, asset_id: int, note_id: int, user: User) -> None:
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)

    row = repo.get(db, asset_id, note_id)
    if not row or row.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Note not found")

    if row.created_by != user.id and not access.is_full_access(user):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    repo.update(db, row, {"deleted_at": datetime.utcnow()})
    record_audit_event(
        db, actor_user_id=user.id, action="asset.note.delete",
        resource_type="asset", resource_id=asset_id, metadata={"note_id": note_id},
    )
