"""
Tests for Module 2 -- Clients (Client List/Details, Contacts, Notes, Tags,
Status, Search/Filter/Sort/Pagination, Soft Delete/Restore, Audit Logs /
Activity Timeline, Dashboard statistics, RBAC).
"""
from app.core.security import hash_password


def _csrf(client):
    return client.cookies.get("vulnasys_csrf")


def _make_user(db_session_factory, email, role_name, username=None):
    from app.models.user import User
    from app.models.role import Role

    db = db_session_factory()
    role = db.query(Role).filter(Role.name == role_name).first()
    user = User(
        username=username or email,
        email=email,
        password_hash=hash_password("Temp-Pw-1!"),
        role_id=role.id,
        must_set_password=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.close()
    return user.id


def _login_as(client, email):
    res = client.post("/auth/login", json={"email": email, "password": "Temp-Pw-1!"})
    assert res.status_code == 200
    return client


def _create_client(client, headers, name, **kwargs):
    payload = {"name": name, **kwargs}
    res = client.post("/clients/", json=payload, headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


# -----------------------------
# CRUD basics
# -----------------------------
def test_create_client(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    body = _create_client(client, headers, "Acme Corp", industry="Finance")
    assert body["name"] == "Acme Corp"
    assert body["industry"] == "Finance"
    assert body["status"] == "Active"
    assert body["deleted_at"] is None
    assert body["tags"] == []
    assert body["contact_count"] == 0
    assert body["note_count"] == 0


def test_create_client_duplicate_name_rejected(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    _create_client(client, headers, "Duplicate Co")
    res = client.post("/clients/", json={"name": "Duplicate Co"}, headers=headers)
    assert res.status_code == 400


def test_create_client_invalid_status_rejected(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    res = client.post(
        "/clients/", json={"name": "Bad Status Co", "status": "NotAStatus"}, headers=headers
    )
    assert res.status_code == 400


def test_create_client_blank_name_rejected(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    res = client.post("/clients/", json={"name": "   "}, headers=headers)
    assert res.status_code == 422


def test_get_client_detail_and_404(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    created = _create_client(client, headers, "Detail Co")
    res = client.get(f"/clients/{created['id']}")
    assert res.status_code == 200
    assert res.json()["name"] == "Detail Co"

    res_missing = client.get("/clients/999999")
    assert res_missing.status_code == 404


def test_update_client(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    created = _create_client(client, headers, "Update Co", industry="Retail")
    res = client.patch(
        f"/clients/{created['id']}",
        json={"industry": "Healthcare", "status": "Prospect"},
        headers=headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["industry"] == "Healthcare"
    assert body["status"] == "Prospect"


def test_update_client_invalid_status_rejected(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    created = _create_client(client, headers, "Update Bad Status Co")
    res = client.patch(
        f"/clients/{created['id']}", json={"status": "NotReal"}, headers=headers
    )
    assert res.status_code == 400


# -----------------------------
# Soft delete / restore
# -----------------------------
def test_archive_and_restore_client(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    created = _create_client(client, headers, "Archive Co")
    cid = created["id"]

    res = client.post(f"/clients/{cid}/archive", headers=headers)
    assert res.status_code == 200
    assert res.json()["deleted_at"] is not None

    # Archiving again should fail
    res2 = client.post(f"/clients/{cid}/archive", headers=headers)
    assert res2.status_code == 400

    # Excluded from default list
    listing = client.get("/clients/", params={"search": "Archive Co"})
    names = [c["name"] for c in listing.json()]
    assert "Archive Co" not in names

    # Visible with include_deleted=true
    listing2 = client.get("/clients/", params={"search": "Archive Co", "include_deleted": True})
    names2 = [c["name"] for c in listing2.json()]
    assert "Archive Co" in names2

    # Restore
    res3 = client.post(f"/clients/{cid}/restore", headers=headers)
    assert res3.status_code == 200
    assert res3.json()["deleted_at"] is None

    # Restoring again should fail
    res4 = client.post(f"/clients/{cid}/restore", headers=headers)
    assert res4.status_code == 400

    # Back in default list
    listing3 = client.get("/clients/", params={"search": "Archive Co"})
    names3 = [c["name"] for c in listing3.json()]
    assert "Archive Co" in names3


# -----------------------------
# Search / filter / sort / pagination
# -----------------------------
def test_list_search_filter_sort_pagination(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    _create_client(client, headers, "Zeta Industries", industry="Manufacturing", status="Active")
    _create_client(client, headers, "Alpha Systems", industry="Technology", status="Prospect")
    _create_client(client, headers, "Beta Manufacturing Co", industry="Manufacturing", status="Active")

    # Search matches name
    res = client.get("/clients/", params={"search": "Zeta"})
    assert res.status_code == 200
    names = [c["name"] for c in res.json()]
    assert "Zeta Industries" in names

    # Search matches industry
    res2 = client.get("/clients/", params={"search": "Manufacturing"})
    names2 = [c["name"] for c in res2.json()]
    assert "Zeta Industries" in names2
    assert "Beta Manufacturing Co" in names2
    assert "Alpha Systems" not in names2

    # Filter by status
    res3 = client.get("/clients/", params={"status": "Prospect"})
    names3 = [c["name"] for c in res3.json()]
    assert "Alpha Systems" in names3
    assert "Zeta Industries" not in names3

    # Filter by industry
    res4 = client.get("/clients/", params={"industry": "Technology"})
    names4 = [c["name"] for c in res4.json()]
    assert names4 == ["Alpha Systems"]

    # Sort by name desc
    res5 = client.get("/clients/", params={"sort_by": "name", "sort_dir": "desc", "limit": 200})
    names5 = [c["name"] for c in res5.json()]
    assert names5 == sorted(names5, reverse=True)

    # Pagination + X-Total-Count header
    res6 = client.get("/clients/", params={"limit": 1, "offset": 0})
    assert res6.status_code == 200
    assert len(res6.json()) == 1
    assert int(res6.headers["X-Total-Count"]) >= 3


# -----------------------------
# RBAC
# -----------------------------
def test_analyst_can_read_but_not_mutate(admin_session):
    from app.db.session import SessionLocal

    _make_user(SessionLocal, "client-analyst@civvarione.com", "Analyst")

    admin_headers = {"X-CSRF-Token": _csrf(admin_session)}
    created = _create_client(admin_session, admin_headers, "RBAC Test Co")

    admin_session.cookies.clear()
    _login_as(admin_session, "client-analyst@civvarione.com")
    analyst_headers = {"X-CSRF-Token": _csrf(admin_session)}

    # Read access allowed
    res_list = admin_session.get("/clients/")
    assert res_list.status_code == 200
    res_get = admin_session.get(f"/clients/{created['id']}")
    assert res_get.status_code == 200

    # Mutations forbidden
    res_create = admin_session.post("/clients/", json={"name": "Analyst Cannot Create"}, headers=analyst_headers)
    assert res_create.status_code == 403

    res_update = admin_session.patch(
        f"/clients/{created['id']}", json={"industry": "X"}, headers=analyst_headers
    )
    assert res_update.status_code == 403

    res_archive = admin_session.post(f"/clients/{created['id']}/archive", headers=analyst_headers)
    assert res_archive.status_code == 403

    res_contact = admin_session.post(
        f"/clients/{created['id']}/contacts", json={"name": "X"}, headers=analyst_headers
    )
    assert res_contact.status_code == 403


def test_project_manager_has_full_access(admin_session):
    from app.db.session import SessionLocal

    _make_user(SessionLocal, "client-pm@civvarione.com", "Project Manager")

    admin_session.cookies.clear()
    _login_as(admin_session, "client-pm@civvarione.com")
    pm_headers = {"X-CSRF-Token": _csrf(admin_session)}

    res = admin_session.post("/clients/", json={"name": "PM Created Co"}, headers=pm_headers)
    assert res.status_code == 200, res.text


# -----------------------------
# Contacts
# -----------------------------
def test_contact_crud(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    created = _create_client(client, headers, "Contacts Co")
    cid = created["id"]

    res = client.post(
        f"/clients/{cid}/contacts",
        json={"name": "Jane Doe", "email": "jane@example.com", "role_type": "technical"},
        headers=headers,
    )
    assert res.status_code == 200
    contact = res.json()
    assert contact["name"] == "Jane Doe"
    assert contact["role_type"] == "technical"

    # Invalid role_type
    res_bad = client.post(
        f"/clients/{cid}/contacts", json={"name": "Bad Role", "role_type": "not-a-role"}, headers=headers
    )
    assert res_bad.status_code == 400

    # List
    res_list = client.get(f"/clients/{cid}/contacts")
    assert res_list.status_code == 200
    assert len(res_list.json()) == 1

    # Client detail should now show contact_count == 1
    res_detail = client.get(f"/clients/{cid}")
    assert res_detail.json()["contact_count"] == 1

    # Update
    res_update = client.patch(
        f"/clients/{cid}/contacts/{contact['id']}", json={"phone": "555-1234"}, headers=headers
    )
    assert res_update.status_code == 200
    assert res_update.json()["phone"] == "555-1234"

    # Delete
    res_delete = client.delete(f"/clients/{cid}/contacts/{contact['id']}", headers=headers)
    assert res_delete.status_code == 204

    res_list2 = client.get(f"/clients/{cid}/contacts")
    assert res_list2.json() == []


# -----------------------------
# Notes
# -----------------------------
def test_note_crud(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    created = _create_client(client, headers, "Notes Co")
    cid = created["id"]

    res = client.post(f"/clients/{cid}/notes", json={"body": "First contact call went well."}, headers=headers)
    assert res.status_code == 200
    note = res.json()
    assert note["body"] == "First contact call went well."
    assert note["created_by_username"] == "admin@civvarione.com"

    res_blank = client.post(f"/clients/{cid}/notes", json={"body": "   "}, headers=headers)
    assert res_blank.status_code == 422

    res_update = client.patch(
        f"/clients/{cid}/notes/{note['id']}", json={"body": "Updated note body."}, headers=headers
    )
    assert res_update.status_code == 200
    assert res_update.json()["body"] == "Updated note body."

    res_delete = client.delete(f"/clients/{cid}/notes/{note['id']}", headers=headers)
    assert res_delete.status_code == 204

    res_list = client.get(f"/clients/{cid}/notes")
    assert res_list.json() == []


# -----------------------------
# Tags
# -----------------------------
def test_tag_add_list_remove_idempotent(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    created = _create_client(client, headers, "Tags Co")
    cid = created["id"]

    res = client.post(f"/clients/{cid}/tags", json={"tag": "high-value"}, headers=headers)
    assert res.status_code == 200
    tag_id = res.json()["id"]

    # Adding the same tag again is idempotent, not an error
    res2 = client.post(f"/clients/{cid}/tags", json={"tag": "high-value"}, headers=headers)
    assert res2.status_code == 200

    res_list = client.get(f"/clients/{cid}/tags")
    assert len(res_list.json()) == 1

    res_detail = client.get(f"/clients/{cid}")
    assert res_detail.json()["tags"] == ["high-value"]

    res_remove = client.delete(f"/clients/{cid}/tags/{tag_id}", headers=headers)
    assert res_remove.status_code == 204

    res_list2 = client.get(f"/clients/{cid}/tags")
    assert res_list2.json() == []


# -----------------------------
# Activity timeline
# -----------------------------
def test_activity_timeline_records_mutations(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    created = _create_client(client, headers, "Timeline Co")
    cid = created["id"]
    client.patch(f"/clients/{cid}", json={"industry": "Energy"}, headers=headers)
    client.post(f"/clients/{cid}/notes", json={"body": "Some note"}, headers=headers)

    res = client.get(f"/clients/{cid}/activity")
    assert res.status_code == 200
    actions = [e["action"] for e in res.json()]
    assert "client.create" in actions
    assert "client.update" in actions
    assert "client.note.create" in actions
    # Most recent first
    timestamps = [e["created_at"] for e in res.json()]
    assert timestamps == sorted(timestamps, reverse=True)
    assert all(e["actor_username"] == "admin@civvarione.com" for e in res.json())


# -----------------------------
# Linked projects (read-only, by client_name match)
# -----------------------------
def test_linked_projects_by_name_match(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    created = _create_client(client, headers, "LinkedProjects Co")
    cid = created["id"]

    client.post(
        "/projects/",
        json={
            "name": "Engagement for LinkedProjects Co",
            "client_name": "LinkedProjects Co",
            "environment": "Prod",
            "start_date": "2026-01-01",
        },
        headers=headers,
    )
    client.post(
        "/projects/",
        json={
            "name": "Unrelated Engagement",
            "client_name": "Some Other Client",
            "environment": "Prod",
            "start_date": "2026-01-01",
        },
        headers=headers,
    )

    res = client.get(f"/clients/{cid}/projects")
    assert res.status_code == 200
    names = [p["name"] for p in res.json()]
    assert "Engagement for LinkedProjects Co" in names
    assert "Unrelated Engagement" not in names


# -----------------------------
# Dashboard statistics
# -----------------------------
def test_client_stats(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    _create_client(client, headers, "Stats Co A", industry="Finance", status="Active")
    _create_client(client, headers, "Stats Co B", industry="Finance", status="Prospect")

    res = client.get("/clients/stats")
    assert res.status_code == 200
    body = res.json()
    assert body["total_clients"] >= 2
    assert body["by_status"]["Active"] >= 1
    assert body["by_status"]["Prospect"] >= 1
    assert any(row["industry"] == "Finance" for row in body["by_industry"])
    assert body["added_last_30_days"] >= 2


def test_stats_route_does_not_collide_with_client_id_route(admin_session):
    """Regression guard: /clients/stats must resolve to the stats endpoint,
    not be swallowed by GET /clients/{client_id}."""
    res = admin_session.get("/clients/stats")
    assert res.status_code == 200
    assert "total_clients" in res.json()
