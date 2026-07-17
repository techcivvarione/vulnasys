"""Module 4 -- Risk Score: deterministic, formula-based, explicitly NOT
AI. These tests recompute the expected score from the documented weights
in app/services/assets/risk_service.py and assert an exact match, proving
the endpoint is reproducible rather than probabilistic."""
from tests.asset_test_helpers import csrf, create_project, create_asset


def _setup_asset(client, headers, name="Risk Asset", **kwargs):
    project = create_project(client, headers, f"{name} Project")
    return create_asset(client, headers, project["id"], name, **kwargs)


def test_low_criticality_out_of_scope_asset_has_low_score(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers, in_scope=False)
    client.patch(f"/assets/{asset['id']}", json={"business_criticality": "Low"}, headers=headers)

    res = client.get(f"/assets/{asset['id']}/risk-score/")
    assert res.status_code == 200
    body = res.json()
    # Low(5) + no services(0) + no auth(0) + not in scope/non-prod(0) + no evidence(0) + findings(0)
    assert body["score"] == 5
    assert {f["factor"] for f in body["factors"]} == {
        "business_criticality", "open_services", "authentication", "exposure", "evidence", "findings",
    }


def test_score_increases_with_criticality_open_services_and_missing_mfa(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers, environment="Production", in_scope=True)
    client.patch(f"/assets/{asset['id']}", json={"business_criticality": "Critical"}, headers=headers)

    client.post(
        f"/assets/{asset['id']}/services/",
        json={"service_type": "HTTP", "port": 80, "state": "open"},
        headers=headers,
    )
    client.post(
        f"/assets/{asset['id']}/services/",
        json={"service_type": "HTTPS", "port": 443, "state": "open"},
        headers=headers,
    )
    client.post(
        f"/assets/{asset['id']}/authentication/",
        json={"auth_type": "Form", "mfa_enabled": False},
        headers=headers,
    )

    res = client.get(f"/assets/{asset['id']}/risk-score/")
    body = res.json()
    # Critical(40) + 2 open services(10) + no-MFA auth(15) + in_scope+prod(20) + no evidence(0) + findings(0)
    assert body["score"] == 85


def test_open_services_component_caps_at_twenty(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    for port in range(10):
        client.post(
            f"/assets/{asset['id']}/services/",
            json={"service_type": "Custom", "port": port, "state": "open"},
            headers=headers,
        )

    res = client.get(f"/assets/{asset['id']}/risk-score/")
    services_factor = next(f for f in res.json()["factors"] if f["factor"] == "open_services")
    assert services_factor["points"] == 20  # 10 services * 5 = 50, capped at 20


def test_score_is_reproducible_across_calls(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res1 = client.get(f"/assets/{asset['id']}/risk-score/").json()
    res2 = client.get(f"/assets/{asset['id']}/risk-score/").json()
    assert res1 == res2


def test_findings_factor_always_zero_and_labeled_reserved(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.get(f"/assets/{asset['id']}/risk-score/")
    findings_factor = next(f for f in res.json()["factors"] if f["factor"] == "findings")
    assert findings_factor["points"] == 0
    assert "not yet built" in findings_factor["detail"]
