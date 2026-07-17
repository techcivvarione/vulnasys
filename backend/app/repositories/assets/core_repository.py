"""Core Asset data access -- get/list/update the Asset row itself, plus
batched aggregate reads used by the Overview tab and the Asset list view.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.asset import Asset
from app.models.asset_user import AssetUser
from app.models.user import User


def get_by_id(db: Session, asset_id: int) -> Asset | None:
    return db.query(Asset).filter(Asset.id == asset_id).first()


def update_fields(db: Session, asset: Asset, fields: dict) -> Asset:
    for key, value in fields.items():
        setattr(asset, key, value)
    db.commit()
    db.refresh(asset)
    return asset


def is_assigned(db: Session, asset_id: int, user_id: int) -> bool:
    return (
        db.query(AssetUser)
        .filter(AssetUser.asset_id == asset_id, AssetUser.user_id == user_id)
        .first()
        is not None
    )


def batch_usernames(db: Session, user_ids: set[int]) -> dict[int, str]:
    if not user_ids:
        return {}
    return {u.id: u.username for u in db.query(User).filter(User.id.in_(user_ids)).all()}
