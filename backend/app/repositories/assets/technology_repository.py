from __future__ import annotations

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.asset_technology import AssetTechnology


def list_for_asset(db: Session, asset_id: int, search: str | None = None) -> list[AssetTechnology]:
    query = db.query(AssetTechnology).filter(AssetTechnology.asset_id == asset_id)
    if search:
        like = f"%{search}%"
        query = query.filter(or_(AssetTechnology.name.ilike(like), AssetTechnology.vendor.ilike(like)))
    return query.order_by(AssetTechnology.name.asc()).all()


def get(db: Session, asset_id: int, technology_id: int) -> AssetTechnology | None:
    return (
        db.query(AssetTechnology)
        .filter(AssetTechnology.id == technology_id, AssetTechnology.asset_id == asset_id)
        .first()
    )


def create(db: Session, **fields) -> AssetTechnology:
    row = AssetTechnology(**fields)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update(db: Session, row: AssetTechnology, fields: dict) -> AssetTechnology:
    for key, value in fields.items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


def delete(db: Session, row: AssetTechnology) -> None:
    db.delete(row)
    db.commit()


def count_for_asset(db: Session, asset_id: int) -> int:
    return db.query(AssetTechnology).filter(AssetTechnology.asset_id == asset_id).count()


def batch_counts(db: Session, asset_ids: list[int]) -> dict[int, int]:
    if not asset_ids:
        return {}
    from sqlalchemy import func

    rows = (
        db.query(AssetTechnology.asset_id, func.count(AssetTechnology.id))
        .filter(AssetTechnology.asset_id.in_(asset_ids))
        .group_by(AssetTechnology.asset_id)
        .all()
    )
    return dict(rows)
