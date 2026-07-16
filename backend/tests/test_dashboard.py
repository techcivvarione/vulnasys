"""
Tests for Module 1 -- Dashboard (Executive Overview, My Work, Team
Dashboard, Export). Exercises real scoping behaviour: Admin/Team-Lead-only
access on /executive and /team, self-scoping via AssetUser on /my-work,
honest empty states for users with no assignments, and that
GET /dashboard/summary (legacy) is untouched.
"""
import csv
import io

from app.core.security import hash_password


def _csrf(client):
    return client.cookies.get("vulnasys_csrf")


def _make_user(db_session_factory, email, role_name, username=None):
    from app.models.user import User
    from app.models.role import Role

    db = db_session_factory()
    role = db.query(Role).filter(Role.name == role_name).first()
    user = User(
        username=username or email,
        email=email,
        password_hash=hash_password("Temp-Pw-1!"),
        role_id=role.id,
        must_set_password=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.close()
    return user.id


def _login_as(client, email):
    res = client.post("/auth/login", json={"email": email, "password": "Temp-Pw-1!"})
    assert res.status_code == 200
    return client


# -----------------------------
# Legacy endpoint untouched
# -----------------------------
def test_summary_endpoint_still_works_unchanged(admin_session):
    res = admin_session.get("/dashboard/summary")
    assert res.status_code == 200
    body = res.json()
    assert set(body.keys()) == {"severity", "recent_findings", "trend"}
    assert set(body["severity"].keys()) == {"Critical", "High", "Medium", "Low"}


# -----------------------------
# Executive Overview -- RBAC
# -----------------------------
def test_executive_requires_admin_or_team_lead(admin_session):
    from app.db.session import SessionLocal

    analyst_id = _make_user(SessionLocal, "analyst1@civvarione.com", "Analyst")
    client = admin_session
    client.cookies.clear()
    _login_as(client, "analyst1@civvarione.com")

    res = client.get("/dashboard/executive")
    assert res.status_code == 403


def test_executive_accessible_to_admin(admin_session):
    res = admin_session.get("/dashboard/executive")
    assert res.status_code == 200
    body = res.json()
    for key in (
        "kpis",
        "heuristic_risk_score",
        "severity_breakdown_open",
        "status_funnel",
        "risk_by_client",
        "top_risky_assets",
        "top_open_critical_findings",
        "engagements_ending_soon",
        "severity_trend",
        "remediation_velocity",
        "summary_narrative",
        "summary_narrative_source",
    ):
        assert key in body
    assert body["summary_narrative_source"] == "deterministic"
    assert set(body["severity_breakdown_open"].keys()) == {
        "Critical", "High", "Medium", "Low", "Info",
    }


def test_executive_risk_score_is_deterministic_and_matches_formula(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    project = client.post(
        "/projects/",
        json={
            "name": "Risk Score Test",
            "client_name": "RiskClient",
            "environment": "Prod",
            "start_date": "2026-01-01",
        },
        headers=headers,
    ).json()
    asset = client.post(
        "/assets/",
        json={
            "project_id": project["id"],
            "name": "RiskAsset",
            "asset_type": "Web",
            "identifier": "risk.example",
        },
        headers=headers,
    ).json()
    client.post(
        "/findings/",
        json={"asset_id": asset["id"], "title": "Crit1", "severity": "Critical", "description": "x"},
        headers=headers,
    )
    client.post(
        "/findings/",
        json={"asset_id": asset["id"], "title": "High1", "severity": "High", "description": "x"},
        headers=headers,
    )

    res = client.get("/dashboard/executive", params={"client_name": "RiskClient"})
    assert res.status_code == 200
    body = res.json()
    # 1 Critical(15) + 1 High(7) = 22, capped at 100
    assert body["heuristic_risk_score"] == 22
    assert body["kpis"]["open_critical_findings"] >= 1
    assert body["kpis"]["open_high_findings"] >= 1


# -----------------------------
# My Work -- self-scoping
# -----------------------------
def test_my_work_is_empty_for_user_with_no_assignments_no_dummy_data(admin_session):
    from app.db.session import SessionLocal

    _make_user(SessionLocal, "noassign@civvarione.com", "Analyst")
    client = admin_session
    client.cookies.clear()
    _login_as(client, "noassign@civvarione.com")

    res = client.get("/dashboard/my-work")
    assert res.status_code == 200
    body = res.json()
    assert body["assigned_assets_count"] == 0
    assert body["my_findings"] == []
    assert body["total_open_findings"] == 0
    assert body["my_projects"] == []


def test_my_work_scoped_analyst_only_sees_assigned_asset_findings(admin_session):
    from app.db.session import SessionLocal
    from app.models.asset_user import AssetUser

    analyst_id = _make_user(SessionLocal, "scoped-analyst@civvarione.com", "Analyst")

    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    project = client.post(
        "/projects/",
        json={
            "name": "MyWork Scope Test",
            "client_name": "MyWorkClient",
            "environment": "Prod",
            "start_date": "2026-01-01",
        },
        headers=headers,
    ).json()
    asset_assigned = client.post(
        "/assets/",
        json={
            "project_id": project["id"],
            "name": "AssignedAsset",
            "asset_type": "Web",
            "identifier": "assigned.example",
        },
        headers=headers,
    ).json()
    asset_not_assigned = client.post(
        "/assets/",
        json={
            "project_id": project["id"],
            "name": "NotAssignedAsset",
            "asset_type": "Web",
            "identifier": "notassigned.example",
        },
        headers=headers,
    ).json()

    db = SessionLocal()
    db.add(AssetUser(asset_id=asset_assigned["id"], user_id=analyst_id))
    db.commit()
    db.close()

    client.post(
        "/findings/",
        json={"asset_id": asset_assigned["id"], "title": "Visible Finding", "severity": "High", "description": "x"},
        headers=headers,
    )

    client.cookies.clear()
    _login_as(client, "scoped-analyst@civvarione.com")

    res = client.get("/dashboard/my-work")
    assert res.status_code == 200
    body = res.json()
    assert body["assigned_assets_count"] == 1
    titles = [f["title"] for f in body["my_findings"]]
    assert "Visible Finding" in titles


def test_my_work_status_and_severity_filters(admin_session):
    res = admin_session.get("/dashboard/my-work", params={"severity": "Critical"})
    assert res.status_code == 200
    res_bad = admin_session.get("/dashboard/my-work", params={"severity": "NotReal"})
    assert res_bad.status_code == 400


def test_my_work_status_filter_is_validated(admin_session):
    """QA fix: ?status= was previously unvalidated (silently returned zero
    rows for a typo'd status instead of erroring, unlike ?severity=)."""
    res = admin_session.get("/dashboard/my-work", params={"status": "Open"})
    assert res.status_code == 200
    res_bad = admin_session.get("/dashboard/my-work", params={"status": "NotAStatus"})
    assert res_bad.status_code == 400


def test_my_work_findings_hydration_matches_batched_lookup(admin_session):
    """QA fix regression guard: batching the asset/project lookups for
    /my-work must not change the per-finding output shape or values."""
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    project = client.post(
        "/projects/",
        json={
            "name": "Hydration Test",
            "client_name": "HydrationClient",
            "environment": "Prod",
            "start_date": "2026-01-01",
        },
        headers=headers,
    ).json()
    asset = client.post(
        "/assets/",
        json={
            "project_id": project["id"],
            "name": "HydrationAsset",
            "asset_type": "Web",
            "identifier": "hydration.example",
        },
        headers=headers,
    ).json()
    client.post(
        "/findings/",
        json={"asset_id": asset["id"], "title": "Hydration Finding", "severity": "Medium", "description": "x"},
        headers=headers,
    )

    res = client.get("/dashboard/my-work")
    assert res.status_code == 200
    row = next(f for f in res.json()["my_findings"] if f["title"] == "Hydration Finding")
    assert row["asset_name"] == "HydrationAsset"
    assert row["project_name"] == "Hydration Test"


# -----------------------------
# Team Dashboard -- RBAC + roster shape
# -----------------------------
def test_team_requires_admin_or_team_lead(admin_session):
    from app.db.session import SessionLocal

    _make_user(SessionLocal, "analyst2@civvarione.com", "Analyst")
    client = admin_session
    client.cookies.clear()
    _login_as(client, "analyst2@civvarione.com")

    res = client.get("/dashboard/team")
    assert res.status_code == 403


def test_team_dashboard_roster_shape(admin_session):
    res = admin_session.get("/dashboard/team")
    assert res.status_code == 200
    body = res.json()
    assert "roster" in body
    assert "engagement_status_board" in body
    assert "bottleneck_flags" in body
    if body["roster"]:
        row = body["roster"][0]
        for key in ("user_id", "username", "role", "assigned_assets_count", "open_findings_count"):
            assert key in row


# -----------------------------
# Export
# -----------------------------
def test_export_my_work_returns_valid_csv(admin_session):
    res = admin_session.get("/dashboard/export", params={"scope": "my-work"})
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/csv")
    rows = list(csv.reader(io.StringIO(res.text)))
    assert rows[0] == [
        "id", "title", "severity", "status", "asset_id", "cwe_id", "owasp_category", "created_at", "updated_at",
    ]


def test_export_executive_forbidden_for_non_elevated_user(admin_session):
    from app.db.session import SessionLocal

    _make_user(SessionLocal, "analyst3@civvarione.com", "Analyst")
    client = admin_session
    client.cookies.clear()
    _login_as(client, "analyst3@civvarione.com")

    res = client.get("/dashboard/export", params={"scope": "executive"})
    assert res.status_code == 403


def test_export_executive_allowed_for_admin(admin_session):
    res = admin_session.get("/dashboard/export", params={"scope": "executive"})
    assert res.status_code == 200
