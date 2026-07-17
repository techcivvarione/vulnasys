"""Module 4 -- Asset Technologies tab: CRUD, search, and RBAC (full-access
required for writes; assigned Analyst reads only)."""
from app.db.session import SessionLocal

from tests.asset_test_helpers import (
    csrf, make_user, login_as, create_project, create_asset, assign_asset,
)


def _setup_asset(client, headers, name="Tech Asset"):
    project = create_project(client, headers, f"{name} Project")
    return create_asset(client, headers, project["id"], name)


def test_create_list_search_technology(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.post(
        f"/assets/{asset['id']}/technologies/",
        json={"name": "Apache", "version": "2.4", "vendor": "ASF"},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    tech = res.json()
    assert tech["name"] == "Apache"

    client.post(
        f"/assets/{asset['id']}/technologies/",
        json={"name": "PostgreSQL"},
        headers=headers,
    )

    res_list = client.get(f"/assets/{asset['id']}/technologies/")
    assert res_list.status_code == 200
    assert len(res_list.json()) == 2

    res_search = client.get(f"/assets/{asset['id']}/technologies/", params={"search": "apa"})
    assert len(res_search.json()) == 1
    assert res_search.json()[0]["name"] == "Apache"


def test_create_technology_rejects_blank_name(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.post(f"/assets/{asset['id']}/technologies/", json={"name": "   "}, headers=headers)
    assert res.status_code == 422


def test_update_and_delete_technology(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    created = client.post(
        f"/assets/{asset['id']}/technologies/", json={"name": "Redis"}, headers=headers
    ).json()

    res = client.patch(
        f"/assets/{asset['id']}/technologies/{created['id']}",
        json={"version": "7.2"},
        headers=headers,
    )
    assert res.status_code == 200
    assert res.json()["version"] == "7.2"

    res_del = client.delete(f"/assets/{asset['id']}/technologies/{created['id']}", headers=headers)
    assert res_del.status_code == 204

    res_list = client.get(f"/assets/{asset['id']}/technologies/")
    assert len(res_list.json()) == 0


def test_technology_404_for_unknown_id(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.patch(
        f"/assets/{asset['id']}/technologies/999999", json={"version": "x"}, headers=headers
    )
    assert res.status_code == 404


def test_assigned_analyst_can_read_but_not_write_technologies(admin_session, client):
    admin = admin_session
    headers = {"X-CSRF-Token": csrf(admin)}
    asset = _setup_asset(admin, headers, "Analyst Tech Asset")

    analyst_id = make_user(SessionLocal, "tech-analyst@civvarione.com", "Analyst")
    assign_asset(SessionLocal, asset["id"], analyst_id)
    login_as(client, "tech-analyst@civvarione.com")

    res_read = client.get(f"/assets/{asset['id']}/technologies/")
    assert res_read.status_code == 200

    res_write = client.post(
        f"/assets/{asset['id']}/technologies/",
        json={"name": "Nope"},
        headers={"X-CSRF-Token": csrf(client)},
    )
    assert res_write.status_code == 403
