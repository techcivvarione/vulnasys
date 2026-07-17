"""Module 4 -- Timeline/Activity (shared audit_log feed) and the honest
Findings placeholder (explicitly NOT built this module -- see
app/api/assets/findings.py docstring)."""
from tests.asset_test_helpers import csrf, create_project, create_asset


def _setup_asset(client, headers, name="Timeline Asset"):
    project = create_project(client, headers, f"{name} Project")
    return create_asset(client, headers, project["id"], name)


def test_timeline_records_actions_chronologically(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    client.post(
        f"/assets/{asset['id']}/technologies/", json={"name": "Nginx"}, headers=headers
    )
    client.post(
        f"/assets/{asset['id']}/notes/", json={"body": "note one"}, headers=headers
    )

    res = client.get(f"/assets/{asset['id']}/timeline")
    assert res.status_code == 200
    actions = [e["action"] for e in res.json()]
    assert actions[0] == "asset.note.create"  # most recent first
    assert "asset.technology.create" in actions
    assert "asset.create" in actions
    assert "X-Total-Count" in res.headers


def test_timeline_events_have_resolved_actor_username(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.get(f"/assets/{asset['id']}/timeline")
    event = res.json()[0]
    assert event["actor_username"] == "admin@civvarione.com"


def test_activity_endpoint_returns_the_same_feed_as_timeline(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    timeline = client.get(f"/assets/{asset['id']}/timeline").json()
    activity = client.get(f"/assets/{asset['id']}/activity").json()
    assert [e["action"] for e in timeline] == [e["action"] for e in activity]


def test_findings_placeholder_is_honest_not_dummy_zero(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.get(f"/assets/{asset['id']}/findings/")
    assert res.status_code == 200
    body = res.json()
    assert body["available"] is False
    assert body["count"] is None  # not 0 -- an honest "not yet available", never dummy data
    assert body["items"] == []
