"""Module 4 -- Screenshots tab: multipart upload, extension validation,
authenticated download, and soft delete."""
import json

from tests.asset_test_helpers import csrf, create_project, create_asset


def _setup_asset(client, headers, name="Screenshot Asset"):
    project = create_project(client, headers, f"{name} Project")
    return create_asset(client, headers, project["id"], name)


def test_upload_screenshot_and_list(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.post(
        f"/assets/{asset['id']}/screenshots/",
        data={"caption": "Login page XSS", "tags": json.dumps(["xss", "login"])},
        files={"file": ("evidence.png", b"\x89PNG\r\n\x1a\nfakepngbytes", "image/png")},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["caption"] == "Login page XSS"
    assert body["tags"] == ["xss", "login"]
    assert body["uploaded_by_username"] == "admin@civvarione.com"
    assert "file_path" not in body  # internal detail, never in the API response

    res_list = client.get(f"/assets/{asset['id']}/screenshots/")
    assert len(res_list.json()) == 1


def test_upload_screenshot_rejects_bad_extension(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.post(
        f"/assets/{asset['id']}/screenshots/",
        files={"file": ("malware.exe", b"MZ-fake-binary", "application/octet-stream")},
        headers=headers,
    )
    assert res.status_code == 400


def test_download_screenshot_roundtrip(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    created = client.post(
        f"/assets/{asset['id']}/screenshots/",
        files={"file": ("proof.png", b"\x89PNG\r\n\x1a\nabc123", "image/png")},
        headers=headers,
    ).json()

    res = client.get(f"/assets/{asset['id']}/screenshots/{created['id']}/download")
    assert res.status_code == 200
    assert res.content == b"\x89PNG\r\n\x1a\nabc123"


def test_soft_delete_screenshot_removes_from_list_but_not_db(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    created = client.post(
        f"/assets/{asset['id']}/screenshots/",
        files={"file": ("del.png", b"\x89PNG\r\n\x1a\nzzz", "image/png")},
        headers=headers,
    ).json()

    res_del = client.delete(
        f"/assets/{asset['id']}/screenshots/{created['id']}", headers=headers
    )
    assert res_del.status_code == 204

    res_list = client.get(f"/assets/{asset['id']}/screenshots/")
    assert len(res_list.json()) == 0

    # Soft-deleted -- download should now 404 (deleted rows are excluded).
    res_download = client.get(f"/assets/{asset['id']}/screenshots/{created['id']}/download")
    assert res_download.status_code == 404
