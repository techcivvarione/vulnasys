"""
Deterministic Asset Risk Score -- explicitly NOT AI, per the module spec
("Deterministic only. NO AI."). Same heuristic-formula convention as
Dashboard's heuristic_risk_score and Projects' at_risk flag: fixed weights,
fully explainable, no model/inference involved anywhere in this file.

Formula (capped at 100):
  business_criticality base : Critical=40 / High=30 / Medium=15 / Low=5
  open services              : +5 per open AssetService row, capped at 20
  authentication exposure    : +15 if any AssetAuthentication record has
                                mfa_enabled=False; +0 if every recorded
                                login surface requires MFA; +0 if none
                                recorded (nothing to penalize yet)
  exposure (scope/env)       : +10 if in_scope is True,
                                +10 more if environment looks production
                                ("production"/"prod", case-insensitive)
  evidence on file            : +2 per AssetEvidence row, capped at 10
                                (documented exposure/signal, not a finding)
  findings placeholder        : +0, reserved term -- Findings are
                                explicitly out of scope for Module 4; this
                                term exists so the formula doesn't need to
                                change shape once Findings ships.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.asset import Asset
from app.repositories.assets import (
    authentication_repository as auth_repo,
    evidence_repository as evidence_repo,
    service_repository as service_repo,
)

_CRITICALITY_POINTS = {"Critical": 40, "High": 30, "Medium": 15, "Low": 5}
_PRODUCTION_HINTS = {"production", "prod"}


def calculate_risk_score(db: Session, asset: Asset) -> tuple[int, list[dict]]:
    factors: list[dict] = []

    crit_points = _CRITICALITY_POINTS.get(asset.business_criticality, 15)
    factors.append({
        "factor": "business_criticality",
        "points": crit_points,
        "detail": f"business_criticality={asset.business_criticality}",
    })

    open_services = service_repo.count_open_for_asset(db, asset.id)
    services_points = min(open_services * 5, 20)
    factors.append({
        "factor": "open_services",
        "points": services_points,
        "detail": f"{open_services} open service(s)",
    })

    auth_points = 0
    auth_detail = "no authentication records"
    if auth_repo.count_for_asset(db, asset.id) > 0:
        if auth_repo.any_without_mfa(db, asset.id):
            auth_points = 15
            auth_detail = "at least one login surface without MFA"
        else:
            auth_detail = "all recorded login surfaces require MFA"
    factors.append({"factor": "authentication", "points": auth_points, "detail": auth_detail})

    exposure_points = 0
    exposure_bits = []
    if asset.in_scope:
        exposure_points += 10
        exposure_bits.append("in scope")
    if asset.environment and asset.environment.strip().lower() in _PRODUCTION_HINTS:
        exposure_points += 10
        exposure_bits.append(f"environment={asset.environment}")
    factors.append({
        "factor": "exposure",
        "points": exposure_points,
        "detail": ", ".join(exposure_bits) or "not in scope / non-production",
    })

    evidence_count = evidence_repo.count_for_asset(db, asset.id)
    evidence_points = min(evidence_count * 2, 10)
    factors.append({
        "factor": "evidence",
        "points": evidence_points,
        "detail": f"{evidence_count} evidence item(s) on file",
    })

    factors.append({
        "factor": "findings",
        "points": 0,
        "detail": "Findings not yet built for this module -- reserved, always 0",
    })

    total = sum(f["points"] for f in factors)
    return min(total, 100), factors
