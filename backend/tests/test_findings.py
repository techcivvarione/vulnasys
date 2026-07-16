"""
Regression test for the CWE/OWASP dead-field bug (audit Section 2.5):
FindingUpdate accepted cwe_id / owasp_category and appeared to succeed,
but the Finding model had no matching columns, so the values were
silently discarded on the next commit/refresh. Both are now real,
persisted columns.
"""


def _csrf(client):
    return client.cookies.get("vulnasys_csrf")


def test_cwe_and_owasp_actually_persist(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    project = client.post(
        "/projects/",
        json={
            "name": "CWE Persistence Test",
            "client_name": "ClientD",
            "environment": "Prod",
            "start_date": "2026-01-01",
        },
        headers=headers,
    ).json()
    asset = client.post(
        "/assets/",
        json={
            "project_id": project["id"],
            "name": "CweAsset",
            "asset_type": "Web",
            "identifier": "cwe.example",
        },
        headers=headers,
    ).json()
    finding = client.post(
        "/findings/",
        json={
            "asset_id": asset["id"],
            "title": "SQL Injection",
            "severity": "Critical",
            "description": "test finding",
        },
        headers=headers,
    ).json()

    assert finding["cwe_id"] is None
    assert finding["owasp_category"] is None

    patch_res = client.patch(
        f"/findings/{finding['id']}",
        json={"cwe_id": "CWE-89", "owasp_category": "A03:2021-Injection"},
        headers=headers,
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["cwe_id"] == "CWE-89"
    assert patch_res.json()["owasp_category"] == "A03:2021-Injection"

    # Re-fetch independently (not just trusting the PATCH response) to
    # prove it actually round-tripped through the database, which is
    # exactly what silently failed before this fix.
    listed = client.get(f"/findings/?asset_id={asset['id']}").json()
    refetched = next(f for f in listed if f["id"] == finding["id"])
    assert refetched["cwe_id"] == "CWE-89"
    assert refetched["owasp_category"] == "A03:2021-Injection"
