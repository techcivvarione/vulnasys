"""Module 4 -- Endpoints tab (search/filter/pagination, parameters_count)
and the nested/flat Parameters views."""
from tests.asset_test_helpers import csrf, create_project, create_asset


def _setup_asset(client, headers, name="Endpoint Asset"):
    project = create_project(client, headers, f"{name} Project")
    return create_asset(client, headers, project["id"], name)


def test_create_endpoint_and_parameters_count(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    ep = client.post(
        f"/assets/{asset['id']}/endpoints/",
        json={"url": "/api/login", "method": "post", "auth_required": False},
        headers=headers,
    ).json()
    assert ep["method"] == "POST"
    assert ep["parameters_count"] == 0

    client.post(
        f"/assets/{asset['id']}/endpoints/{ep['id']}/parameters",
        json={"name": "username", "location": "body"},
        headers=headers,
    )
    client.post(
        f"/assets/{asset['id']}/endpoints/{ep['id']}/parameters",
        json={"name": "password", "location": "body"},
        headers=headers,
    )

    res_list = client.get(f"/assets/{asset['id']}/endpoints/")
    assert res_list.json()[0]["parameters_count"] == 2


def test_endpoint_rejects_invalid_method_and_status(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    res = client.post(
        f"/assets/{asset['id']}/endpoints/", json={"url": "/x", "method": "FETCH"}, headers=headers
    )
    assert res.status_code == 400

    res2 = client.post(
        f"/assets/{asset['id']}/endpoints/",
        json={"url": "/y", "status": "Broken"},
        headers=headers,
    )
    assert res2.status_code == 400


def test_endpoint_search_and_status_filter_and_pagination(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    for i in range(3):
        client.post(
            f"/assets/{asset['id']}/endpoints/",
            json={"url": f"/api/resource/{i}", "status": "Active"},
            headers=headers,
        )
    client.post(
        f"/assets/{asset['id']}/endpoints/",
        json={"url": "/admin/panel", "status": "Untested"},
        headers=headers,
    )

    res_search = client.get(f"/assets/{asset['id']}/endpoints/", params={"search": "admin"})
    assert len(res_search.json()) == 1

    res_status = client.get(f"/assets/{asset['id']}/endpoints/", params={"status": "Active"})
    assert len(res_status.json()) == 3

    res_page = client.get(f"/assets/{asset['id']}/endpoints/", params={"limit": 2, "offset": 0})
    assert len(res_page.json()) == 2
    assert res_page.headers["X-Total-Count"] == "4"


def test_parameter_flat_asset_view_includes_endpoint_url(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    ep = client.post(
        f"/assets/{asset['id']}/endpoints/", json={"url": "/api/search"}, headers=headers
    ).json()
    client.post(
        f"/assets/{asset['id']}/endpoints/{ep['id']}/parameters",
        json={"name": "q", "location": "query"},
        headers=headers,
    )

    res = client.get(f"/assets/{asset['id']}/parameters")
    assert res.status_code == 200
    body = res.json()
    assert len(body) == 1
    assert body[0]["endpoint_url"] == "/api/search"
    assert body[0]["name"] == "q"


def test_parameter_rejects_invalid_location(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    ep = client.post(
        f"/assets/{asset['id']}/endpoints/", json={"url": "/api/x"}, headers=headers
    ).json()

    res = client.post(
        f"/assets/{asset['id']}/endpoints/{ep['id']}/parameters",
        json={"name": "bad", "location": "carrier-pigeon"},
        headers=headers,
    )
    assert res.status_code == 400


def test_delete_endpoint_and_parameter(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": csrf(client)}
    asset = _setup_asset(client, headers)

    ep = client.post(
        f"/assets/{asset['id']}/endpoints/", json={"url": "/api/y"}, headers=headers
    ).json()
    param = client.post(
        f"/assets/{asset['id']}/endpoints/{ep['id']}/parameters",
        json={"name": "id", "location": "path"},
        headers=headers,
    ).json()

    res_del_param = client.delete(
        f"/assets/{asset['id']}/endpoints/{ep['id']}/parameters/{param['id']}", headers=headers
    )
    assert res_del_param.status_code == 204

    res_del_ep = client.delete(f"/assets/{asset['id']}/endpoints/{ep['id']}", headers=headers)
    assert res_del_ep.status_code == 204
