from __future__ import annotations

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.asset_screenshot import AssetScreenshot


def list_for_asset(db: Session, asset_id: int, include_deleted: bool = False) -> list[AssetScreenshot]:
    query = db.query(AssetScreenshot).filter(AssetScreenshot.asset_id == asset_id)
    if not include_deleted:
        query = query.filter(AssetScreenshot.deleted_at.is_(None))
    return query.order_by(AssetScreenshot.created_at.desc()).all()


def get(db: Session, asset_id: int, screenshot_id: int) -> AssetScreenshot | None:
    return (
        db.query(AssetScreenshot)
        .filter(AssetScreenshot.id == screenshot_id, AssetScreenshot.asset_id == asset_id)
        .first()
    )


def create(db: Session, **fields) -> AssetScreenshot:
    row = AssetScreenshot(**fields)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update(db: Session, row: AssetScreenshot, fields: dict) -> AssetScreenshot:
    for key, value in fields.items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


def count_for_asset(db: Session, asset_id: int) -> int:
    return (
        db.query(AssetScreenshot)
        .filter(AssetScreenshot.asset_id == asset_id, AssetScreenshot.deleted_at.is_(None))
        .count()
    )


def batch_counts(db: Session, asset_ids: list[int]) -> dict[int, int]:
    if not asset_ids:
        return {}
    rows = (
        db.query(AssetScreenshot.asset_id, func.count(AssetScreenshot.id))
        .filter(AssetScreenshot.asset_id.in_(asset_ids), AssetScreenshot.deleted_at.is_(None))
        .group_by(AssetScreenshot.asset_id)
        .all()
    )
    return dict(rows)
