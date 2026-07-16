"""
Regression tests for the cross-project / cross-asset data leak (audit
Section 2.5 / 3.2): list_assets and list_findings previously ignored the
project_id / asset_id query parameters the frontend has always sent,
returning every record the caller's role could see regardless of which
project/asset page they were viewing.
"""


def _csrf(client):
    return client.cookies.get("vulnasys_csrf")


def test_assets_are_scoped_by_project_id(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    p1 = client.post(
        "/projects/",
        json={
            "name": "Scoping Test P1",
            "client_name": "ClientA",
            "environment": "Prod",
            "start_date": "2026-01-01",
        },
        headers=headers,
    ).json()
    p2 = client.post(
        "/projects/",
        json={
            "name": "Scoping Test P2",
            "client_name": "ClientB",
            "environment": "Prod",
            "start_date": "2026-01-01",
        },
        headers=headers,
    ).json()

    a1 = client.post(
        "/assets/",
        json={
            "project_id": p1["id"],
            "name": "Asset-Scope-P1",
            "asset_type": "Web",
            "identifier": "p1.scope-test.example",
        },
        headers=headers,
    ).json()
    client.post(
        "/assets/",
        json={
            "project_id": p2["id"],
            "name": "Asset-Scope-P2",
            "asset_type": "Web",
            "identifier": "p2.scope-test.example",
        },
        headers=headers,
    )

    res = client.get(f"/assets/?project_id={p1['id']}")
    assert res.status_code == 200
    names = [a["name"] for a in res.json()]
    assert "Asset-Scope-P1" in names
    assert "Asset-Scope-P2" not in names, (
        "list_assets?project_id=X leaked an asset belonging to a "
        "different project -- this is the exact cross-project data "
        "exposure bug fixed in Phase 1"
    )


def test_findings_are_scoped_by_asset_id(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    project = client.post(
        "/projects/",
        json={
            "name": "Finding Scope Test",
            "client_name": "ClientC",
            "environment": "Prod",
            "start_date": "2026-01-01",
        },
        headers=headers,
    ).json()

    asset1 = client.post(
        "/assets/",
        json={
            "project_id": project["id"],
            "name": "FindingScopeAsset1",
            "asset_type": "Web",
            "identifier": "fs1.example",
        },
        headers=headers,
    ).json()
    asset2 = client.post(
        "/assets/",
        json={
            "project_id": project["id"],
            "name": "FindingScopeAsset2",
            "asset_type": "Web",
            "identifier": "fs2.example",
        },
        headers=headers,
    ).json()

    client.post(
        "/findings/",
        json={
            "asset_id": asset1["id"],
            "title": "Finding on Asset 1",
            "severity": "High",
            "description": "x",
        },
        headers=headers,
    )
    client.post(
        "/findings/",
        json={
            "asset_id": asset2["id"],
            "title": "Finding on Asset 2",
            "severity": "High",
            "description": "x",
        },
        headers=headers,
    )

    res = client.get(f"/findings/?asset_id={asset1['id']}")
    assert res.status_code == 200
    titles = [f["title"] for f in res.json()]
    assert "Finding on Asset 1" in titles
    assert "Finding on Asset 2" not in titles, (
        "list_findings?asset_id=X leaked a finding belonging to a "
        "different asset"
    )
