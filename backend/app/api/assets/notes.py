from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.auth.deps import get_current_user
from app.core.csrf import verify_csrf

from app.api.schemas.assets.note import AssetNoteCreate, AssetNoteUpdate, AssetNoteOut
from app.services.assets import note_service as svc
from app.repositories.assets import core_repository

router = APIRouter(prefix="/assets/{asset_id}/notes", tags=["asset-notes"])


def _hydrate(db: Session, rows):
    author_ids = {r.created_by for r in rows if r.created_by}
    mention_ids = {uid for r in rows if r.mentioned_user_ids for uid in r.mentioned_user_ids}
    names = core_repository.batch_usernames(db, author_ids | mention_ids)
    out = []
    for r in rows:
        item = AssetNoteOut.model_validate(r)
        item.created_by_username = names.get(r.created_by)
        item.mentioned_usernames = [names[i] for i in (r.mentioned_user_ids or []) if i in names] or None
        out.append(item)
    return out


@router.get("/", response_model=list[AssetNoteOut])
def list_notes(
    asset_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = svc.list_notes(db, asset_id, user)
    return _hydrate(db, rows)


@router.post("/", response_model=AssetNoteOut)
def create_note(
    asset_id: int,
    payload: AssetNoteCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    row = svc.create_note(db, asset_id, payload, user)
    return _hydrate(db, [row])[0]


@router.patch("/{note_id}", response_model=AssetNoteOut)
def update_note(
    asset_id: int,
    note_id: int,
    payload: AssetNoteUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    row = svc.update_note(db, asset_id, note_id, payload, user)
    return _hydrate(db, [row])[0]


@router.delete("/{note_id}", status_code=204)
def delete_note(
    asset_id: int,
    note_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    svc.delete_note(db, asset_id, note_id, user)
