from __future__ import annotations

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.asset_service import AssetService


def list_for_asset(db: Session, asset_id: int, state: str | None = None) -> list[AssetService]:
    query = db.query(AssetService).filter(AssetService.asset_id == asset_id)
    if state:
        query = query.filter(AssetService.state == state)
    return query.order_by(AssetService.port.asc().nullslast()).all()


def get(db: Session, asset_id: int, service_id: int) -> AssetService | None:
    return (
        db.query(AssetService)
        .filter(AssetService.id == service_id, AssetService.asset_id == asset_id)
        .first()
    )


def create(db: Session, **fields) -> AssetService:
    row = AssetService(**fields)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update(db: Session, row: AssetService, fields: dict) -> AssetService:
    for key, value in fields.items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


def delete(db: Session, row: AssetService) -> None:
    db.delete(row)
    db.commit()


def count_open_for_asset(db: Session, asset_id: int) -> int:
    return (
        db.query(AssetService)
        .filter(AssetService.asset_id == asset_id, AssetService.state == "open")
        .count()
    )


def count_for_asset(db: Session, asset_id: int) -> int:
    return db.query(AssetService).filter(AssetService.asset_id == asset_id).count()


def batch_counts(db: Session, asset_ids: list[int]) -> dict[int, int]:
    if not asset_ids:
        return {}
    rows = (
        db.query(AssetService.asset_id, func.count(AssetService.id))
        .filter(AssetService.asset_id.in_(asset_ids))
        .group_by(AssetService.asset_id)
        .all()
    )
    return dict(rows)
