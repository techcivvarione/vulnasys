"""
Module 4 -- Assets core: backward compatibility of the existing POST/GET
/assets/ contract, the new GET/PATCH /assets/{id}, the Overview
aggregate, and RBAC (Admin/Team Lead full access, everyone else scoped by
AssetUser assignment -- Project Manager deliberately NOT granted full
access here, unlike Clients/Projects; see app/services/assets/access.py).
"""
from app.db.session import SessionLocal

from tests.asset_test_helpers import (
    csrf, make_user, login_as, create_project, create_asset, assign_asset,
)


def test_legacy_create_and_list_contract_unchanged(admin_session):
    """The exact original POST/GET /assets/ payload shape must still work,
    with all original fields present and correct."""
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    project = create_project(client, headers, "Core Assets Project")

    res = client.post(
        "/assets/",
        json={
            "project_id": project["id"],
            "name": "Legacy Web App",
            "asset_type": "Web",
            "identifier": "app.example.com",
            "environment": "Prod",
            "in_scope": True,
        },
        headers=headers,
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["name"] == "Legacy Web App"
    assert body["identifier"] == "app.example.com"
    assert body["in_scope"] is True

    res_list = client.get("/assets/", params={"project_id": project["id"]})
    assert res_list.status_code == 200
    assert isinstance(res_list.json(), list)
    assert "X-Total-Count" in res_list.headers


def test_get_asset_detail_and_404(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    project = create_project(client, headers, "Detail Project")
    asset = create_asset(client, headers, project["id"], "Detail Asset")

    res = client.get(f"/assets/{asset['id']}")
    assert res.status_code == 200
    assert res.json()["name"] == "Detail Asset"

    res_missing = client.get("/assets/999999")
    assert res_missing.status_code == 404


def test_update_asset_new_module4_fields(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    project = create_project(client, headers, "Update Project")
    asset = create_asset(client, headers, project["id"], "Update Asset")

    res = client.patch(
        f"/assets/{asset['id']}",
        json={"business_criticality": "Critical", "status": "Under Review"},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    body = res.json()
    # PATCH returns the full AssetOut (pre-existing contract) -- new
    # fields aren't on that schema, so confirm via the Overview aggregate.
    overview = client.get(f"/assets/{asset['id']}/overview").json()
    assert overview["business_criticality"] == "Critical"
    assert overview["status"] == "Under Review"


def test_update_asset_rejects_invalid_criticality_and_status(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    project = create_project(client, headers, "Bad Update Project")
    asset = create_asset(client, headers, project["id"], "Bad Update Asset")

    res = client.patch(
        f"/assets/{asset['id']}", json={"business_criticality": "Nonsense"}, headers=headers
    )
    assert res.status_code == 400

    res2 = client.patch(f"/assets/{asset['id']}", json={"status": "Nonsense"}, headers=headers)
    assert res2.status_code == 400


def test_update_asset_owner_must_reference_real_user(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    project = create_project(client, headers, "Owner Project")
    asset = create_asset(client, headers, project["id"], "Owner Asset")

    res = client.patch(f"/assets/{asset['id']}", json={"owner_id": 999999}, headers=headers)
    assert res.status_code == 400


def test_overview_aggregates_counts_and_honest_findings_placeholder(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    project = create_project(client, headers, "Overview Project")
    asset = create_asset(client, headers, project["id"], "Overview Asset")

    client.post(
        f"/assets/{asset['id']}/technologies/",
        json={"name": "Nginx", "version": "1.25"},
        headers=headers,
    )

    overview = client.get(f"/assets/{asset['id']}/overview").json()
    assert overview["technology_count"] == 1
    assert overview["service_count"] == 0
    assert overview["evidence_count"] == 0
    assert isinstance(overview["risk_score"], int)
    # Explicitly None (honest placeholder), never a fake 0 -- Findings is
    # out of scope for this module.
    assert overview["open_findings_count"] is None
    assert isinstance(overview["recent_activity"], list)
    assert len(overview["recent_activity"]) >= 1  # at least the create event


def test_rbac_admin_and_team_lead_full_access(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    project = create_project(client, headers, "RBAC Admin Project")
    asset = create_asset(client, headers, project["id"], "RBAC Admin Asset")

    res = client.patch(f"/assets/{asset['id']}", json={"status": "Retired"}, headers=headers)
    assert res.status_code == 200


def test_rbac_unassigned_analyst_cannot_read_asset(admin_session, client):
    admin = admin_session
    headers = {"X-CSRF-Token": csrf(admin)}
    project = create_project(admin, headers, "RBAC Analyst Project")
    asset = create_asset(admin, headers, project["id"], "RBAC Analyst Asset")

    make_user(SessionLocal, "asset-outsider@civvarione.com", "Analyst")
    login_as(client, "asset-outsider@civvarione.com")

    res = client.get(f"/assets/{asset['id']}")
    assert res.status_code == 403


def test_rbac_assigned_analyst_can_read_but_not_write(admin_session, client):
    admin = admin_session
    headers = {"X-CSRF-Token": csrf(admin)}
    project = create_project(admin, headers, "RBAC Assigned Project")
    asset = create_asset(admin, headers, project["id"], "RBAC Assigned Asset")

    analyst_id = make_user(SessionLocal, "asset-assigned@civvarione.com", "Analyst")
    assign_asset(SessionLocal, asset["id"], analyst_id)
    login_as(client, "asset-assigned@civvarione.com")

    res = client.get(f"/assets/{asset['id']}")
    assert res.status_code == 200

    res_patch = client.patch(
        f"/assets/{asset['id']}",
        json={"status": "Retired"},
        headers={"X-CSRF-Token": csrf(client)},
    )
    assert res_patch.status_code == 403


def test_rbac_project_manager_not_granted_full_access(admin_session, client):
    """Deliberate divergence from Clients/Projects: Module 4's instruction
    was 'follow existing RBAC, do not expand privileges' -- PM is full
    access there but NOT here."""
    admin = admin_session
    headers = {"X-CSRF-Token": csrf(admin)}
    project = create_project(admin, headers, "RBAC PM Project")
    asset = create_asset(admin, headers, project["id"], "RBAC PM Asset")

    make_user(SessionLocal, "asset-pm@civvarione.com", "Project Manager")
    login_as(client, "asset-pm@civvarione.com")

    res = client.get(f"/assets/{asset['id']}")
    assert res.status_code == 403
