"""Module 4 -- Evidence tab (explicitly NOT Findings): text-based
creation, file-based multipart upload, type-path enforcement, and
download."""
from tests.asset_test_helpers import csrf, create_project, create_asset


def _setup_asset(client, headers, name="Evidence Asset"):
    project = create_project(client, headers, f"{name} Project")
    return create_asset(client, headers, project["id"], name)


def test_create_text_evidence(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.post(
        f"/assets/{asset['id']}/evidence/",
        json={
            "evidence_type": "nmap_output",
            "title": "Initial port scan",
            "content": "22/tcp open ssh\n80/tcp open http",
            "tags": ["recon"],
        },
        headers=headers,
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["evidence_type"] == "nmap_output"
    assert body["content"].startswith("22/tcp")
    assert body["has_file"] is False


def test_text_evidence_rejects_file_type_and_blank_content(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.post(
        f"/assets/{asset['id']}/evidence/",
        json={"evidence_type": "image", "title": "x", "content": "y"},
        headers=headers,
    )
    assert res.status_code == 400  # image is a file-based type, wrong endpoint

    res2 = client.post(
        f"/assets/{asset['id']}/evidence/",
        json={"evidence_type": "log", "title": "x", "content": "   "},
        headers=headers,
    )
    assert res2.status_code == 422


def test_upload_file_evidence_and_download(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.post(
        f"/assets/{asset['id']}/evidence/upload",
        data={"evidence_type": "image", "title": "Screenshot of SQLi"},
        files={"file": ("sqli.png", b"\x89PNG\r\n\x1a\nsqli-evidence", "image/png")},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["has_file"] is True
    assert body["evidence_type"] == "image"

    res_dl = client.get(f"/assets/{asset['id']}/evidence/{body['id']}/download")
    assert res_dl.status_code == 200
    assert res_dl.content == b"\x89PNG\r\n\x1a\nsqli-evidence"


def test_upload_file_evidence_rejects_text_type(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.post(
        f"/assets/{asset['id']}/evidence/upload",
        data={"evidence_type": "log", "title": "Wrong path"},
        files={"file": ("log.txt", b"log contents", "text/plain")},
        headers=headers,
    )
    assert res.status_code == 400  # log is a text-based type, wrong endpoint


def test_list_evidence_filters_by_type(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    client.post(
        f"/assets/{asset['id']}/evidence/",
        json={"evidence_type": "http_request", "title": "req1", "content": "GET / HTTP/1.1"},
        headers=headers,
    )
    client.post(
        f"/assets/{asset['id']}/evidence/",
        json={"evidence_type": "command_output", "title": "cmd1", "content": "whoami"},
        headers=headers,
    )

    res = client.get(f"/assets/{asset['id']}/evidence/", params={"evidence_type": "http_request"})
    assert len(res.json()) == 1
    assert res.json()[0]["title"] == "req1"


def test_delete_evidence(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    created = client.post(
        f"/assets/{asset['id']}/evidence/",
        json={"evidence_type": "log", "title": "to-delete", "content": "data"},
        headers=headers,
    ).json()

    res_del = client.delete(f"/assets/{asset['id']}/evidence/{created['id']}", headers=headers)
    assert res_del.status_code == 204

    res_list = client.get(f"/assets/{asset['id']}/evidence/")
    assert len(res_list.json()) == 0
