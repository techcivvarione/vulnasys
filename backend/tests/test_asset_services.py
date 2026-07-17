"""Module 4 -- Asset Services tab (HTTP/HTTPS/SSH/etc, port/state/banner):
CRUD, allowed-value validation, and state filtering."""
from tests.asset_test_helpers import csrf, create_project, create_asset


def _setup_asset(client, headers, name="Svc Asset"):
    project = create_project(client, headers, f"{name} Project")
    return create_asset(client, headers, project["id"], name)


def test_create_service_and_list(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.post(
        f"/assets/{asset['id']}/services/",
        json={"service_type": "SSH", "port": 22, "state": "open", "banner": "OpenSSH 9.6"},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["service_type"] == "SSH"
    assert body["state"] == "open"

    res_list = client.get(f"/assets/{asset['id']}/services/")
    assert len(res_list.json()) == 1


def test_create_service_rejects_invalid_type_and_state(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.post(
        f"/assets/{asset['id']}/services/", json={"service_type": "Telnet"}, headers=headers
    )
    assert res.status_code == 400

    res2 = client.post(
        f"/assets/{asset['id']}/services/",
        json={"service_type": "HTTP", "state": "half-open"},
        headers=headers,
    )
    assert res2.status_code == 400


def test_filter_services_by_state(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    client.post(
        f"/assets/{asset['id']}/services/",
        json={"service_type": "HTTP", "port": 80, "state": "open"},
        headers=headers,
    )
    client.post(
        f"/assets/{asset['id']}/services/",
        json={"service_type": "FTP", "port": 21, "state": "closed"},
        headers=headers,
    )

    res_open = client.get(f"/assets/{asset['id']}/services/", params={"state": "open"})
    assert len(res_open.json()) == 1
    assert res_open.json()[0]["service_type"] == "HTTP"


def test_update_and_delete_service(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    created = client.post(
        f"/assets/{asset['id']}/services/",
        json={"service_type": "Database", "port": 5432},
        headers=headers,
    ).json()

    res = client.patch(
        f"/assets/{asset['id']}/services/{created['id']}",
        json={"state": "closed"},
        headers=headers,
    )
    assert res.status_code == 200
    assert res.json()["state"] == "closed"

    res_del = client.delete(f"/assets/{asset['id']}/services/{created['id']}", headers=headers)
    assert res_del.status_code == 204
