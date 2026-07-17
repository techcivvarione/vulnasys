"""Module 4 -- Authentication tab. Highest-priority assertion: no
password/secret is ever accepted or echoed back -- metadata (username,
role) only."""
from tests.asset_test_helpers import csrf, create_project, create_asset


def _setup_asset(client, headers, name="Auth Asset"):
    project = create_project(client, headers, f"{name} Project")
    return create_asset(client, headers, project["id"], name)


def test_create_authentication_metadata_only(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.post(
        f"/assets/{asset['id']}/authentication/",
        json={
            "login_url": "https://app.example.com/login",
            "auth_type": "Form",
            "roles": ["admin", "user"],
            "test_accounts": [{"username": "testuser1", "role": "user"}],
            "mfa_enabled": False,
        },
        headers=headers,
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["test_accounts"] == [{"username": "testuser1", "role": "user"}]
    assert "password" not in body
    assert body["mfa_enabled"] is False


def test_create_authentication_rejects_unknown_password_field_silently_ignored(admin_session):
    """The schema has no password field at all -- a caller that tries to
    smuggle one in gets it silently dropped by pydantic, never persisted
    or echoed back."""
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.post(
        f"/assets/{asset['id']}/authentication/",
        json={
            "auth_type": "Basic",
            "test_accounts": [{"username": "u1", "role": "admin", "password": "hunter2"}],
        },
        headers=headers,
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["test_accounts"] == [{"username": "u1", "role": "admin"}]
    assert "password" not in str(body["test_accounts"])


def test_create_authentication_rejects_invalid_auth_type(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.post(
        f"/assets/{asset['id']}/authentication/", json={"auth_type": "Carrier Pigeon"}, headers=headers
    )
    assert res.status_code == 400


def test_update_and_delete_authentication(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    created = client.post(
        f"/assets/{asset['id']}/authentication/", json={"auth_type": "OAuth2"}, headers=headers
    ).json()

    res = client.patch(
        f"/assets/{asset['id']}/authentication/{created['id']}",
        json={"mfa_enabled": True},
        headers=headers,
    )
    assert res.status_code == 200
    assert res.json()["mfa_enabled"] is True

    res_del = client.delete(
        f"/assets/{asset['id']}/authentication/{created['id']}", headers=headers
    )
    assert res_del.status_code == 204
