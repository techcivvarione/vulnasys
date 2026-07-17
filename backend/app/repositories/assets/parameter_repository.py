from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.asset_endpoint import AssetEndpoint
from app.models.asset_parameter import AssetParameter


def list_for_endpoint(db: Session, endpoint_id: int) -> list[AssetParameter]:
    return (
        db.query(AssetParameter)
        .filter(AssetParameter.endpoint_id == endpoint_id)
        .order_by(AssetParameter.name.asc())
        .all()
    )


def list_for_asset(db: Session, asset_id: int) -> list[tuple[AssetParameter, str]]:
    """Flat, asset-level view for the Parameters tab: every parameter
    across every endpoint on this asset, joined with the endpoint's URL."""
    return (
        db.query(AssetParameter, AssetEndpoint.url)
        .join(AssetEndpoint, AssetEndpoint.id == AssetParameter.endpoint_id)
        .filter(AssetEndpoint.asset_id == asset_id)
        .order_by(AssetEndpoint.url.asc(), AssetParameter.name.asc())
        .all()
    )


def get(db: Session, endpoint_id: int, parameter_id: int) -> AssetParameter | None:
    return (
        db.query(AssetParameter)
        .filter(AssetParameter.id == parameter_id, AssetParameter.endpoint_id == endpoint_id)
        .first()
    )


def create(db: Session, **fields) -> AssetParameter:
    row = AssetParameter(**fields)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update(db: Session, row: AssetParameter, fields: dict) -> AssetParameter:
    for key, value in fields.items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


def delete(db: Session, row: AssetParameter) -> None:
    db.delete(row)
    db.commit()
