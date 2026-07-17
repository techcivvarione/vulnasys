from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.asset_note import AssetNote


def list_for_asset(db: Session, asset_id: int, include_deleted: bool = False) -> list[AssetNote]:
    query = db.query(AssetNote).filter(AssetNote.asset_id == asset_id)
    if not include_deleted:
        query = query.filter(AssetNote.deleted_at.is_(None))
    return query.order_by(AssetNote.created_at.desc()).all()


def get(db: Session, asset_id: int, note_id: int) -> AssetNote | None:
    return db.query(AssetNote).filter(AssetNote.id == note_id, AssetNote.asset_id == asset_id).first()


def create(db: Session, **fields) -> AssetNote:
    row = AssetNote(**fields)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update(db: Session, row: AssetNote, fields: dict) -> AssetNote:
    for key, value in fields.items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row
