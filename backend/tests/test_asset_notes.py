"""Module 4 -- Notes tab: @mention parsing against real usernames, edit
history reconstructed from audit_log (previous_body in event_metadata),
and soft delete."""
from app.db.session import SessionLocal

from tests.asset_test_helpers import (
    csrf, make_user, login_as, create_project, create_asset, assign_asset,
)


def _setup_asset(client, headers, name="Notes Asset"):
    project = create_project(client, headers, f"{name} Project")
    return create_asset(client, headers, project["id"], name)


def test_create_note_parses_real_mentions_only(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    make_user(SessionLocal, "mentioned-user@civvarione.com", "Analyst", username="mentioned-user@civvarione.com")

    res = client.post(
        f"/assets/{asset['id']}/notes/",
        json={"body": "Ping @mentioned-user@civvarione.com and @not-a-real-user about this."},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["mentioned_usernames"] == ["mentioned-user@civvarione.com"]


def test_create_note_rejects_blank_body(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.post(f"/assets/{asset['id']}/notes/", json={"body": "   "}, headers=headers)
    assert res.status_code == 422


def test_update_note_records_previous_body_in_audit_log(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    created = client.post(
        f"/assets/{asset['id']}/notes/", json={"body": "Original text"}, headers=headers
    ).json()

    res = client.patch(
        f"/assets/{asset['id']}/notes/{created['id']}",
        json={"body": "Edited text"},
        headers=headers,
    )
    assert res.status_code == 200
    assert res.json()["body"] == "Edited text"

    timeline = client.get(f"/assets/{asset['id']}/timeline").json()
    update_event = next(e for e in timeline if e["action"] == "asset.note.update")
    assert update_event["event_metadata"]["previous_body"] == "Original text"


def test_soft_delete_note(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    created = client.post(
        f"/assets/{asset['id']}/notes/", json={"body": "Delete me"}, headers=headers
    ).json()

    res_del = client.delete(f"/assets/{asset['id']}/notes/{created['id']}", headers=headers)
    assert res_del.status_code == 204

    res_list = client.get(f"/assets/{asset['id']}/notes/")
    assert len(res_list.json()) == 0


def test_assigned_analyst_can_write_own_note_but_not_edit_others(admin_session, client):
    """Notes are the one Module 4 sub-resource any assigned user (not just
    full-access roles) can write to -- but only the author (or a
    full-access role) may edit/delete it."""
    admin = admin_session
    headers = {"X-CSRF-Token": csrf(admin)}
    asset = _setup_asset(admin, headers, "Note RBAC Asset")

    analyst_a = make_user(SessionLocal, "note-analyst-a@civvarione.com", "Analyst")
    analyst_b = make_user(SessionLocal, "note-analyst-b@civvarione.com", "Analyst")
    assign_asset(SessionLocal, asset["id"], analyst_a)
    assign_asset(SessionLocal, asset["id"], analyst_b)

    login_as(client, "note-analyst-a@civvarione.com")
    a_headers = {"X-CSRF-Token": csrf(client)}
    created = client.post(
        f"/assets/{asset['id']}/notes/", json={"body": "Analyst A's own note"}, headers=a_headers
    )
    assert created.status_code == 200
    note_id = created.json()["id"]

    login_as(client, "note-analyst-b@civvarione.com")
    b_headers = {"X-CSRF-Token": csrf(client)}
    res_edit = client.patch(
        f"/assets/{asset['id']}/notes/{note_id}",
        json={"body": "B tries to edit A's note"},
        headers=b_headers,
    )
    assert res_edit.status_code == 403
