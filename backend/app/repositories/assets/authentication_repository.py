from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.asset_authentication import AssetAuthentication


def list_for_asset(db: Session, asset_id: int) -> list[AssetAuthentication]:
    return (
        db.query(AssetAuthentication)
        .filter(AssetAuthentication.asset_id == asset_id)
        .order_by(AssetAuthentication.created_at.desc())
        .all()
    )


def get(db: Session, asset_id: int, auth_id: int) -> AssetAuthentication | None:
    return (
        db.query(AssetAuthentication)
        .filter(AssetAuthentication.id == auth_id, AssetAuthentication.asset_id == asset_id)
        .first()
    )


def create(db: Session, **fields) -> AssetAuthentication:
    row = AssetAuthentication(**fields)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update(db: Session, row: AssetAuthentication, fields: dict) -> AssetAuthentication:
    for key, value in fields.items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


def delete(db: Session, row: AssetAuthentication) -> None:
    db.delete(row)
    db.commit()


def any_without_mfa(db: Session, asset_id: int) -> bool:
    return (
        db.query(AssetAuthentication)
        .filter(AssetAuthentication.asset_id == asset_id, AssetAuthentication.mfa_enabled.is_(False))
        .first()
        is not None
    )


def count_for_asset(db: Session, asset_id: int) -> int:
    return db.query(AssetAuthentication).filter(AssetAuthentication.asset_id == asset_id).count()
