import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.db.session import get_db
from app.auth.deps import get_current_user
from app.deps.auth import require_role
from app.models.finding import Finding
from app.models.project import Project
from app.models.asset import Asset
from app.models.asset_user import AssetUser
from app.models.user import User
from app.core.constants import ALLOWED_SEVERITIES
from app.core.audit import record_audit_event

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def dashboard_summary(
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    # Severity counts
    severities = ["Critical", "High", "Medium", "Low"]
    severity_counts = {}

    for sev in severities:
        severity_counts[sev] = (
            db.query(Finding)
            .filter(Finding.severity == sev)
            .count()
        )

    # Recent findings
    recent_findings = (
        db.query(Finding)
        .order_by(Finding.created_at.desc())
        .limit(5)
        .all()
    )

    recent_findings_data = [
        {
            "id": f.id,
            "title": f.title,
            "severity": f.severity,
        }
        for f in recent_findings
    ]

    # Trend: last 7 days
    today = datetime.utcnow()
    trend = []

    for i in range(6, -1, -1):
        start = (today - timedelta(days=i)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        end = start + timedelta(days=1)

        count = (
            db.query(Finding)
            .filter(Finding.created_at >= start)
            .filter(Finding.created_at < end)
            .count()
        )
        trend.append(count)

    return {
        "severity": severity_counts,
        "recent_findings": recent_findings_data,
        "trend": trend,
    }


# ============================================================================
# Module 1 -- Dashboard (PRD Section 3, Module 1: Executive Overview,
# My Work, Team Dashboard)
#
# Everything below is additive. GET /dashboard/summary above is UNCHANGED
# for backward compatibility with any existing consumer.
#
# Documented scope decisions (per "no placeholders / no dummy data / use
# real backend APIs" and "do not redesign or expand beyond the PRD"):
#
#   - Real roles in this codebase today are Admin, Team Lead, Analyst,
#     Project Manager (app/db/bootstrap.py). The PRD's RBAC section
#     assumes a 7-role model that does not exist yet. Every other scoped
#     endpoint in this app (projects.py, assets.py, findings.py) treats
#     only Admin/Team Lead as "elevated" and scopes everyone else --
#     including Project Manager -- through AssetUser. Executive Overview
#     and Team Dashboard follow that same convention rather than silently
#     granting Project Manager org-wide visibility no other module gives
#     it today. This can be revisited explicitly if desired.
#   - The PRD's "AI Features" (narrative summaries, anomaly flagging,
#     staffing suggestions) require AI infrastructure that does not exist
#     yet (PRD Modules 13-16, unbuilt). Where the PRD calls for narrative
#     text, a deterministic, explicitly-labeled non-AI summary is built
#     from real aggregates instead.
#   - Retests, comments/mentions, capacity/hours tracking, "recently
#     viewed" tracking, and PDF/PPT export all depend on modules that do
#     not exist yet. These PRD-listed components are omitted rather than
#     stubbed with fake data. CSV export is provided as a real, working
#     substitute for PDF/PPT export.
#   - No new database tables or columns were added. AssetUser (existing,
#     Phase 1) is the only real user<->asset assignment mechanism and is
#     used for all "my work" / "team" scoping below. There is still no
#     endpoint anywhere in the app to assign a user to an asset except
#     auto-assignment of the creator on POST /assets/ -- a pre-existing
#     gap, unchanged, out of scope for a dashboard-only change.
# ============================================================================

ALL_SEVERITIES = ["Critical", "High", "Medium", "Low", "Info"]
OPEN_STATUSES = ["Open", "Retest"]
CLOSED_STATUSES = ["Fixed", "Closed", "Accepted Risk"]
# Mirrors findings.py's update_finding() allowed_statuses set. QA fix: the
# ?status= filter below previously accepted any string unvalidated (not a
# security issue -- the ORM parameterizes it -- but inconsistent with how
# every other status-accepting input in this app is validated).
ALLOWED_FINDING_STATUSES = {"Open", "Fixed", "Retest", "Accepted Risk", "Closed"}

# Deterministic, documented weighting -- NOT an AI/ML score.
SEVERITY_WEIGHTS = {"Critical": 15, "High": 7, "Medium": 3, "Low": 1, "Info": 0}


def _is_elevated(user: User) -> bool:
    return user.role.name in ("Admin", "Team Lead")


def _severity_breakdown(query) -> dict:
    """Given a Finding query, return counts for all 5 severities (incl. Info,
    which the legacy /summary endpoint above omits -- fixed here without
    touching /summary)."""
    rows = (
        query.with_entities(Finding.severity, func.count(Finding.id))
        .group_by(Finding.severity)
        .all()
    )
    counts = {sev: 0 for sev in ALL_SEVERITIES}
    for sev, count in rows:
        if sev in counts:
            counts[sev] = count
    return counts


def _heuristic_risk_score(severity_counts: dict) -> int:
    """
    heuristic_risk_score = min(100, Critical*15 + High*7 + Medium*3 + Low*1)

    Deterministic and explicitly labeled as a heuristic, not an AI score --
    there is no AI/ML infrastructure in this codebase yet (PRD Modules
    13-16 are unbuilt).
    """
    raw = sum(
        severity_counts.get(sev, 0) * weight
        for sev, weight in SEVERITY_WEIGHTS.items()
    )
    return min(100, raw)


def _age_days(dt: datetime) -> int:
    return max(0, (datetime.utcnow() - dt).days)


def _my_asset_ids(db: Session, user: User) -> list[int]:
    return [
        row[0]
        for row in db.query(AssetUser.asset_id)
        .filter(AssetUser.user_id == user.id)
        .all()
    ]


def _batch_assets_and_projects(db: Session, asset_ids: set):
    """
    Batch-fetch Asset and Project rows referenced by a set of asset ids,
    keyed by id. QA fix: replaces per-row `db.query(...).first()` lookups
    inside loops (N+1 pattern) with two bounded IN-queries regardless of
    how many rows are being hydrated.
    """
    assets_by_id = (
        {a.id: a for a in db.query(Asset).filter(Asset.id.in_(asset_ids)).all()}
        if asset_ids
        else {}
    )
    project_ids = {a.project_id for a in assets_by_id.values()}
    projects_by_id = (
        {p.id: p for p in db.query(Project).filter(Project.id.in_(project_ids)).all()}
        if project_ids
        else {}
    )
    return assets_by_id, projects_by_id


def _my_findings_query(db: Session, user: User):
    """
    "My" findings = findings on assets I'm assigned to, OR findings I
    personally created. This applies uniformly regardless of role --
    Admin/Team Lead already get org-wide data via /executive and /team;
    /my-work is always genuinely self-scoped for every role, matching the
    PRD's "content is always self-scoped" permission note for My Work.
    """
    asset_ids = _my_asset_ids(db, user)
    if asset_ids:
        return db.query(Finding).filter(
            (Finding.asset_id.in_(asset_ids)) | (Finding.created_by == user.id)
        )
    return db.query(Finding).filter(Finding.created_by == user.id)


# -----------------------------
# EXECUTIVE OVERVIEW (Admin, Team Lead)
# -----------------------------
@router.get("/executive")
def dashboard_executive(
    days: int = Query(30, ge=1, le=365),
    client_name: str | None = Query(None),
    engagement_type: str | None = Query(None),
    user: User = Depends(require_role("Admin", "Team Lead")),
    db: Session = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(days=days)

    project_query = db.query(Project)
    if client_name:
        project_query = project_query.filter(Project.client_name == client_name)
    if engagement_type:
        project_query = project_query.filter(Project.engagement_type == engagement_type)

    scoped = bool(client_name or engagement_type)
    project_ids = [p.id for p in project_query.all()] if scoped else None

    if scoped:
        finding_query = (
            db.query(Finding)
            .join(Asset, Finding.asset_id == Asset.id)
            .filter(Asset.project_id.in_(project_ids))
        )
    else:
        finding_query = db.query(Finding)

    open_severity = _severity_breakdown(finding_query.filter(Finding.status.in_(OPEN_STATUSES)))
    all_severity = _severity_breakdown(finding_query)

    active_engagements = project_query.filter(Project.status == "Active").count()

    # MTTR: mean age (created_at -> updated_at) of findings resolved within
    # the window. Uses updated_at as a resolution-time proxy since findings
    # don't store an explicit resolved_at column -- a status transition is
    # the only thing that updates updated_at after creation.
    resolved = (
        finding_query.filter(Finding.status.in_(CLOSED_STATUSES))
        .filter(Finding.updated_at >= since)
        .all()
    )
    mttr_days = (
        round(
            sum((f.updated_at - f.created_at).total_seconds() for f in resolved)
            / len(resolved)
            / 86400,
            1,
        )
        if resolved
        else None
    )

    status_funnel = {s: 0 for s in OPEN_STATUSES + CLOSED_STATUSES}
    for status, count in (
        finding_query.with_entities(Finding.status, func.count(Finding.id))
        .group_by(Finding.status)
        .all()
    ):
        status_funnel[status] = status_funnel.get(status, 0) + count

    # Risk by client (business-unit heatmap substitute: Project.client_name
    # is the only real grouping field that exists; there is no
    # "business unit" concept in the schema).
    risk_by_client_rows = (
        db.query(Project.client_name, Finding.severity, func.count(Finding.id))
        .join(Asset, Asset.project_id == Project.id)
        .join(Finding, Finding.asset_id == Asset.id)
        .filter(Finding.status.in_(OPEN_STATUSES))
        .group_by(Project.client_name, Finding.severity)
        .all()
    )
    risk_by_client_map: dict = {}
    for client, sev, count in risk_by_client_rows:
        entry = risk_by_client_map.setdefault(client, {s: 0 for s in ALL_SEVERITIES})
        entry[sev] = count
    risk_by_client = sorted(
        (
            {
                "client_name": client,
                "open_findings": sum(counts.values()),
                "heuristic_risk_score": _heuristic_risk_score(counts),
                "severity": counts,
            }
            for client, counts in risk_by_client_map.items()
        ),
        key=lambda r: r["heuristic_risk_score"],
        reverse=True,
    )[:10]

    # Top 10 riskiest assets
    asset_rows = (
        db.query(
            Asset.id, Asset.name, Project.id, Project.name, Finding.severity, func.count(Finding.id)
        )
        .join(Project, Asset.project_id == Project.id)
        .join(Finding, Finding.asset_id == Asset.id)
        .filter(Finding.status.in_(OPEN_STATUSES))
        .group_by(Asset.id, Asset.name, Project.id, Project.name, Finding.severity)
        .all()
    )
    asset_map: dict = {}
    for asset_id, asset_name, project_id, project_name, sev, count in asset_rows:
        entry = asset_map.setdefault(
            asset_id,
            {
                "asset_id": asset_id,
                "asset_name": asset_name,
                "project_id": project_id,
                "project_name": project_name,
                "severity": {s: 0 for s in ALL_SEVERITIES},
            },
        )
        entry["severity"][sev] = count
    top_risky_assets = sorted(
        (
            {
                **entry,
                "open_findings": sum(entry["severity"].values()),
                "heuristic_risk_score": _heuristic_risk_score(entry["severity"]),
            }
            for entry in asset_map.values()
        ),
        key=lambda a: a["heuristic_risk_score"],
        reverse=True,
    )[:10]

    # Top open critical findings (bounded to 10). QA fix: this previously
    # ran up to 3 lookup queries per row (asset, project, owner) -- up to
    # 30 extra queries for a 10-row page. Batched into 3 IN-queries total,
    # independent of row count. Output shape is unchanged.
    top_critical = (
        finding_query.filter(Finding.severity == "Critical")
        .filter(Finding.status.in_(OPEN_STATUSES))
        .order_by(Finding.created_at.asc())
        .limit(10)
        .all()
    )
    assets_by_id, projects_by_id = _batch_assets_and_projects(
        db, {f.asset_id for f in top_critical}
    )
    owner_ids = {f.created_by for f in top_critical}
    owners_by_id = (
        {u.id: u for u in db.query(User).filter(User.id.in_(owner_ids)).all()}
        if owner_ids
        else {}
    )
    top_critical_data = []
    for f in top_critical:
        asset = assets_by_id.get(f.asset_id)
        project = projects_by_id.get(asset.project_id) if asset else None
        owner = owners_by_id.get(f.created_by)
        top_critical_data.append(
            {
                "id": f.id,
                "title": f.title,
                "client_name": project.client_name if project else None,
                "asset_name": asset.name if asset else None,
                "age_days": _age_days(f.created_at),
                # No assignee field exists on Finding (see gap notes above);
                # the finding's creator is used as the honest substitute
                # for "owner" rather than inventing an assignment.
                "owner_username": owner.username if owner else None,
            }
        )

    # Engagements ending within 7 days
    today = datetime.utcnow().date()
    week_out = today + timedelta(days=7)
    ending_soon = (
        project_query.filter(Project.end_date.isnot(None))
        .filter(Project.end_date >= today)
        .filter(Project.end_date <= week_out)
        .order_by(Project.end_date.asc())
        .all()
    )
    ending_soon_data = [
        {
            "id": p.id,
            "name": p.name,
            "client_name": p.client_name,
            "end_date": p.end_date.isoformat() if p.end_date else None,
        }
        for p in ending_soon
    ]

    # Severity trend, daily, over the requested window
    severity_trend = []
    for i in range(days - 1, -1, -1):
        day_start = (datetime.utcnow() - timedelta(days=i)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        day_end = day_start + timedelta(days=1)
        day_counts = _severity_breakdown(
            finding_query.filter(Finding.created_at >= day_start, Finding.created_at < day_end)
        )
        severity_trend.append({"date": day_start.date().isoformat(), **day_counts})

    # Remediation velocity, weekly (opened vs. closed)
    remediation_velocity = []
    num_weeks = max(1, days // 7)
    for w in range(num_weeks - 1, -1, -1):
        week_start = (datetime.utcnow() - timedelta(days=(w + 1) * 7)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        week_end = week_start + timedelta(days=7)
        opened = finding_query.filter(
            Finding.created_at >= week_start, Finding.created_at < week_end
        ).count()
        closed = finding_query.filter(
            Finding.status.in_(CLOSED_STATUSES),
            Finding.updated_at >= week_start,
            Finding.updated_at < week_end,
        ).count()
        remediation_velocity.append(
            {"week_start": week_start.date().isoformat(), "opened": opened, "closed": closed}
        )

    org_risk_score = _heuristic_risk_score(open_severity)

    narrative = (
        f"{active_engagements} active engagement(s); {open_severity['Critical']} open critical "
        f"and {open_severity['High']} open high finding(s) in scope. "
        f"Heuristic risk score is {org_risk_score}/100."
    )
    if mttr_days is not None:
        narrative += f" Mean time to resolution over the last {days} days is {mttr_days} day(s)."
    if ending_soon_data:
        narrative += f" {len(ending_soon_data)} engagement(s) ending within 7 days."

    return {
        "generated_at": datetime.utcnow().isoformat(),
        "filters_applied": {
            "days": days,
            "client_name": client_name,
            "engagement_type": engagement_type,
        },
        "kpis": {
            "active_engagements": active_engagements,
            "open_critical_findings": open_severity["Critical"],
            "open_high_findings": open_severity["High"],
            "total_open_findings": sum(open_severity.values()),
            "mttr_days": mttr_days,
        },
        "heuristic_risk_score": org_risk_score,
        "severity_breakdown_open": open_severity,
        "severity_breakdown_all": all_severity,
        "status_funnel": status_funnel,
        "risk_by_client": risk_by_client,
        "top_risky_assets": top_risky_assets,
        "top_open_critical_findings": top_critical_data,
        "engagements_ending_soon": ending_soon_data,
        "severity_trend": severity_trend,
        "remediation_velocity": remediation_velocity,
        "summary_narrative": narrative,
        "summary_narrative_source": "deterministic",  # explicitly NOT AI-generated
    }


# -----------------------------
# MY WORK (all authenticated users, always self-scoped)
# -----------------------------
@router.get("/my-work")
def dashboard_my_work(
    days: int = Query(30, ge=1, le=365),
    status: str | None = Query(None),
    severity: str | None = Query(None),
    project_id: int | None = Query(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    my_asset_ids = _my_asset_ids(db, user)
    base_query = _my_findings_query(db, user)

    if status:
        if status not in ALLOWED_FINDING_STATUSES:
            raise HTTPException(status_code=400, detail="Invalid status")
        base_query = base_query.filter(Finding.status == status)
    if severity:
        if severity not in ALLOWED_SEVERITIES:
            raise HTTPException(status_code=400, detail="Invalid severity")
        base_query = base_query.filter(Finding.severity == severity)
    if project_id:
        base_query = base_query.join(Asset, Finding.asset_id == Asset.id).filter(
            Asset.project_id == project_id
        )

    open_severity = _severity_breakdown(base_query.filter(Finding.status.in_(OPEN_STATUSES)))

    # QA fix: batched asset/project lookups (was one query per row, up to
    # 100 extra queries for a 50-row page). Output shape is unchanged.
    my_findings = base_query.order_by(Finding.created_at.desc()).limit(50).all()
    assets_by_id, projects_by_id = _batch_assets_and_projects(
        db, {f.asset_id for f in my_findings}
    )
    my_findings_data = []
    for f in my_findings:
        asset = assets_by_id.get(f.asset_id)
        project = projects_by_id.get(asset.project_id) if asset else None
        my_findings_data.append(
            {
                "id": f.id,
                "title": f.title,
                "severity": f.severity,
                "status": f.status,
                "asset_name": asset.name if asset else None,
                "project_name": project.name if project else None,
                "age_days": _age_days(f.created_at),
            }
        )

    my_projects = []
    if my_asset_ids:
        proj_rows = (
            db.query(Project)
            .join(Asset, Asset.project_id == Project.id)
            .filter(Asset.id.in_(my_asset_ids))
            .distinct()
            .all()
        )
        my_projects = [
            {
                "id": p.id,
                "name": p.name,
                "client_name": p.client_name,
                "end_date": p.end_date.isoformat() if p.end_date else None,
            }
            for p in proj_rows
        ]

    # Personal burndown: findings I'm responsible for that were closed
    # per day over the window (updated_at used as the closure-time proxy,
    # same convention as Executive Overview's MTTR/remediation velocity).
    burndown = []
    for i in range(days - 1, -1, -1):
        day_start = (datetime.utcnow() - timedelta(days=i)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        day_end = day_start + timedelta(days=1)
        closed_count = base_query.filter(
            Finding.status.in_(CLOSED_STATUSES),
            Finding.updated_at >= day_start,
            Finding.updated_at < day_end,
        ).count()
        burndown.append({"date": day_start.date().isoformat(), "closed": closed_count})

    total_open = sum(open_severity.values())
    narrative = f"You have {total_open} open finding(s) across {len(my_asset_ids)} assigned asset(s)"
    narrative += (
        f", including {open_severity['Critical']} critical and {open_severity['High']} high severity."
        if (open_severity["Critical"] or open_severity["High"])
        else "."
    )

    return {
        "generated_at": datetime.utcnow().isoformat(),
        "filters_applied": {
            "days": days,
            "status": status,
            "severity": severity,
            "project_id": project_id,
        },
        "assigned_assets_count": len(my_asset_ids),
        "my_projects": my_projects,
        "severity_breakdown_open": open_severity,
        "total_open_findings": total_open,
        "my_findings": my_findings_data,
        "burndown": burndown,
        "summary_narrative": narrative,
        "summary_narrative_source": "deterministic",
    }


# -----------------------------
# TEAM DASHBOARD (Admin, Team Lead)
# -----------------------------
@router.get("/team")
def dashboard_team(
    days: int = Query(30, ge=1, le=365),
    project_id: int | None = Query(None),
    user: User = Depends(require_role("Admin", "Team Lead")),
    db: Session = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(days=days)
    users = db.query(User).all()

    roster = []
    for u in users:
        asset_ids = _my_asset_ids(db, u)

        if asset_ids:
            u_findings_query = db.query(Finding).filter(Finding.asset_id.in_(asset_ids))
            if project_id:
                u_findings_query = u_findings_query.join(
                    Asset, Finding.asset_id == Asset.id
                ).filter(Asset.project_id == project_id)
            open_findings_count = u_findings_query.filter(Finding.status.in_(OPEN_STATUSES)).count()
        else:
            open_findings_count = 0

        findings_created_count = (
            db.query(Finding)
            .filter(Finding.created_by == u.id, Finding.created_at >= since)
            .count()
        )

        roster.append(
            {
                "user_id": u.id,
                "username": u.username,
                "email": u.email,
                "role": u.role.name,
                "assigned_assets_count": len(asset_ids),
                "open_findings_count": open_findings_count,
                "findings_created_count": findings_created_count,
            }
        )

    team_average_open = (
        round(sum(r["open_findings_count"] for r in roster) / len(roster), 1) if roster else 0
    )
    # Bottleneck flagging: deterministic threshold (>1.5x team average),
    # not an AI/ML anomaly detector -- no AI infra exists yet.
    bottleneck_flags = [
        {
            "user_id": r["user_id"],
            "username": r["username"],
            "open_findings_count": r["open_findings_count"],
            "team_average_open_findings": team_average_open,
        }
        for r in roster
        if team_average_open > 0 and r["open_findings_count"] > team_average_open * 1.5
    ]

    engagement_status_board = {}
    status_query = db.query(Project.status, func.count(Project.id))
    if project_id:
        status_query = status_query.filter(Project.id == project_id)
    for status, count in status_query.group_by(Project.status).all():
        engagement_status_board[status] = count

    throughput_rows = (
        db.query(User.username, func.count(Finding.id))
        .join(Finding, Finding.created_by == User.id)
        .filter(Finding.created_at >= since)
        .group_by(User.username)
        .all()
    )
    throughput_by_user = [
        {"username": username, "findings_created": count} for username, count in throughput_rows
    ]

    return {
        "generated_at": datetime.utcnow().isoformat(),
        "filters_applied": {"days": days, "project_id": project_id},
        "roster": sorted(roster, key=lambda r: r["open_findings_count"], reverse=True),
        "team_average_open_findings": team_average_open,
        "bottleneck_flags": bottleneck_flags,
        "engagement_status_board": engagement_status_board,
        "throughput_by_user": throughput_by_user,
    }


# -----------------------------
# EXPORT (real CSV substitute for the PRD's PDF/PPT export action)
# -----------------------------
@router.get("/export")
def dashboard_export(
    scope: str = Query("my-work", pattern="^(executive|my-work)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Real, working substitute for the PRD's "Export snapshot to PDF/PPT"
    action. PDF/PPT generation is not a runtime dependency of this backend
    and adding one is out of scope for a dashboard-only change; CSV is a
    genuine, immediately usable export rather than a placeholder button.
    """
    if scope == "executive" and not _is_elevated(user):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    if scope == "executive":
        findings = (
            db.query(Finding)
            .filter(Finding.status.in_(OPEN_STATUSES))
            .order_by(Finding.created_at.desc())
            .all()
        )
    else:
        findings = _my_findings_query(db, user).order_by(Finding.created_at.desc()).all()

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        ["id", "title", "severity", "status", "asset_id", "cwe_id", "owasp_category", "created_at", "updated_at"]
    )
    for f in findings:
        writer.writerow(
            [
                f.id,
                f.title,
                f.severity,
                f.status,
                f.asset_id,
                f.cwe_id or "",
                f.owasp_category or "",
                f.created_at.isoformat(),
                f.updated_at.isoformat(),
            ]
        )
    buffer.seek(0)

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="dashboard.export",
        resource_type="dashboard",
        resource_id=None,
        metadata={"scope": scope},
    )

    filename = f"vulnasys_dashboard_{scope}_{datetime.utcnow().strftime('%Y%m%d')}.csv"
    return StreamingResponse(
        buffer,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
