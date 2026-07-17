from __future__ import annotations

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.asset_evidence import AssetEvidence


def list_for_asset(db: Session, asset_id: int, evidence_type: str | None = None) -> list[AssetEvidence]:
    query = db.query(AssetEvidence).filter(AssetEvidence.asset_id == asset_id)
    if evidence_type:
        query = query.filter(AssetEvidence.evidence_type == evidence_type)
    return query.order_by(AssetEvidence.created_at.desc()).all()


def get(db: Session, asset_id: int, evidence_id: int) -> AssetEvidence | None:
    return (
        db.query(AssetEvidence)
        .filter(AssetEvidence.id == evidence_id, AssetEvidence.asset_id == asset_id)
        .first()
    )


def create(db: Session, **fields) -> AssetEvidence:
    row = AssetEvidence(**fields)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update(db: Session, row: AssetEvidence, fields: dict) -> AssetEvidence:
    for key, value in fields.items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


def delete(db: Session, row: AssetEvidence) -> None:
    db.delete(row)
    db.commit()


def count_for_asset(db: Session, asset_id: int) -> int:
    return db.query(AssetEvidence).filter(AssetEvidence.asset_id == asset_id).count()


def batch_counts(db: Session, asset_ids: list[int]) -> dict[int, int]:
    if not asset_ids:
        return {}
    rows = (
        db.query(AssetEvidence.asset_id, func.count(AssetEvidence.id))
        .filter(AssetEvidence.asset_id.in_(asset_ids))
        .group_by(AssetEvidence.asset_id)
        .all()
    )
    return dict(rows)
