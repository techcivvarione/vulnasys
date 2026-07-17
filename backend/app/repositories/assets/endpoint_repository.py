from __future__ import annotations

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models.asset_endpoint import AssetEndpoint
from app.models.asset_parameter import AssetParameter


def list_for_asset(
    db: Session,
    asset_id: int,
    *,
    search: str | None = None,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[AssetEndpoint], int]:
    query = db.query(AssetEndpoint).filter(AssetEndpoint.asset_id == asset_id)
    if search:
        like = f"%{search}%"
        query = query.filter(or_(AssetEndpoint.url.ilike(like), AssetEndpoint.notes.ilike(like)))
    if status:
        query = query.filter(AssetEndpoint.status == status)

    total = query.count()
    items = query.order_by(AssetEndpoint.created_at.desc()).offset(offset).limit(limit).all()
    return items, total


def get(db: Session, asset_id: int, endpoint_id: int) -> AssetEndpoint | None:
    return (
        db.query(AssetEndpoint)
        .filter(AssetEndpoint.id == endpoint_id, AssetEndpoint.asset_id == asset_id)
        .first()
    )


def create(db: Session, **fields) -> AssetEndpoint:
    row = AssetEndpoint(**fields)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update(db: Session, row: AssetEndpoint, fields: dict) -> AssetEndpoint:
    for key, value in fields.items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


def delete(db: Session, row: AssetEndpoint) -> None:
    db.delete(row)
    db.commit()


def count_for_asset(db: Session, asset_id: int) -> int:
    return db.query(AssetEndpoint).filter(AssetEndpoint.asset_id == asset_id).count()


def batch_counts(db: Session, asset_ids: list[int]) -> dict[int, int]:
    if not asset_ids:
        return {}
    rows = (
        db.query(AssetEndpoint.asset_id, func.count(AssetEndpoint.id))
        .filter(AssetEndpoint.asset_id.in_(asset_ids))
        .group_by(AssetEndpoint.asset_id)
        .all()
    )
    return dict(rows)


def batch_parameter_counts(db: Session, endpoint_ids: list[int]) -> dict[int, int]:
    if not endpoint_ids:
        return {}
    rows = (
        db.query(AssetParameter.endpoint_id, func.count(AssetParameter.id))
        .filter(AssetParameter.endpoint_id.in_(endpoint_ids))
        .group_by(AssetParameter.endpoint_id)
        .all()
    )
    return dict(rows)
