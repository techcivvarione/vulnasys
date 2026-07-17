"""Aggregates every count + the risk score + recent activity for the
Overview tab. `open_findings_count` is deliberately None, not 0 -- Findings
is out of scope for this module (see app/api/schemas/assets/overview.py),
and reporting a confirmed zero would be dishonest placeholder data."""
from __future__ import annotations

from app.models.user import User
from app.repositories.assets import (
    technology_repository as tech_repo,
    service_repository as service_repo,
    endpoint_repository as endpoint_repo,
    screenshot_repository as screenshot_repo,
    evidence_repository as evidence_repo,
    core_repository as core_repo,
)
from app.services.assets import access, risk_service, timeline_service
from sqlalchemy.orm import Session


def get_overview(db: Session, asset_id: int, user: User) -> dict:
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)

    risk_score, _factors = risk_service.calculate_risk_score(db, asset)

    owner_username = None
    if asset.owner_id:
        names = core_repo.batch_usernames(db, {asset.owner_id})
        owner_username = names.get(asset.owner_id)

    return {
        "id": asset.id,
        "name": asset.name,
        "identifier": asset.identifier,
        "environment": asset.environment,
        "business_criticality": asset.business_criticality,
        "owner_id": asset.owner_id,
        "owner_username": owner_username,
        "status": asset.status,
        "in_scope": asset.in_scope,
        "risk_score": risk_score,
        "open_findings_count": None,
        "evidence_count": evidence_repo.count_for_asset(db, asset.id),
        "technology_count": tech_repo.count_for_asset(db, asset.id),
        "service_count": service_repo.count_for_asset(db, asset.id),
        "endpoint_count": endpoint_repo.count_for_asset(db, asset.id),
        "screenshot_count": screenshot_repo.count_for_asset(db, asset.id),
        "recent_activity": timeline_service.recent_activity(db, asset.id, limit=5),
    }
