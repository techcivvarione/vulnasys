"""
Tests for Module 3 -- Projects (Engagements): backward compatibility of the
existing POST/GET /projects/ contract, CRUD, search/filter/sort/pagination,
Client linkage sync, Scope & ROE, Team & Assignments, Milestones,
Methodology Checklist, Comments/Collaboration, Closure/Archival, and RBAC
(including the new Analyst team-scoping this module enables).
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
    user_id = user.id
    db.close()
    return user_id


def _login_as(client, email):
    res = client.post("/auth/login", json={"email": email, "password": "Temp-Pw-1!"})
    assert res.status_code == 200
    return client


def _create_project(client, headers, name, **kwargs):
    payload = {
        "name": name,
        "client_name": kwargs.pop("client_name", "Some Client"),
        "environment": kwargs.pop("environment", "Prod"),
        "start_date": kwargs.pop("start_date", "2026-01-01"),
        **kwargs,
    }
    res = client.post("/projects/", json=payload, headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


# ============================================================================
# Backward compatibility -- existing contract
# ============================================================================
def test_legacy_create_payload_still_works_unchanged(admin_session):
    """The exact payload shape accepted before Module 3 (no client_id, no
    methodology_standard) must still produce a 200 with all the original
    fields present and correct."""
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    res = client.post(
        "/projects/",
        json={
            "name": "Legacy Shape Project",
            "client_name": "Legacy Client",
            "environment": "Prod",
            "start_date": "2026-01-01",
            "end_date": "2026-02-01",
        },
        headers=headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["name"] == "Legacy Shape Project"
    assert body["client_name"] == "Legacy Client"
    assert body["environment"] == "Prod"
    assert body["status"] == "Active"
    # New fields present but harmless for an old caller that ignores them
    assert body["client_id"] is None
    assert body["deleted_at"] is None
    assert body["at_risk"] in (True, False)


def test_legacy_list_endpoint_still_returns_array_with_total_count_header(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    _create_project(client, headers, "List Compat Project")

    res = client.get("/projects/")
    assert res.status_code == 200
    assert isinstance(res.json(), list)
    assert "X-Total-Count" in res.headers


# ============================================================================
# CRUD
# ============================================================================
def test_get_project_detail_and_404(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Detail Project")

    res = client.get(f"/projects/{created['id']}")
    assert res.status_code == 200
    assert res.json()["name"] == "Detail Project"

    res_missing = client.get("/projects/999999")
    assert res_missing.status_code == 404


def test_update_project(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Update Project")

    res = client.patch(
        f"/projects/{created['id']}",
        json={"methodology_standard": "OWASP WSTG", "engagement_type": "Web"},
        headers=headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["methodology_standard"] == "OWASP WSTG"
    assert body["engagement_type"] == "Web"


def test_update_project_invalid_status_and_methodology_rejected(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Bad Update Project")

    res = client.patch(f"/projects/{created['id']}", json={"status": "NotReal"}, headers=headers)
    assert res.status_code == 400

    res2 = client.patch(
        f"/projects/{created['id']}", json={"methodology_standard": "Not A Standard"}, headers=headers
    )
    assert res2.status_code == 400


def test_archive_and_restore_project(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Archive Project")
    pid = created["id"]

    res = client.post(f"/projects/{pid}/archive", headers=headers)
    assert res.status_code == 200
    assert res.json()["deleted_at"] is not None

    res2 = client.post(f"/projects/{pid}/archive", headers=headers)
    assert res2.status_code == 400

    listing = client.get("/projects/", params={"search": "Archive Project"})
    assert "Archive Project" not in [p["name"] for p in listing.json()]

    listing2 = client.get("/projects/", params={"search": "Archive Project", "include_deleted": True})
    assert "Archive Project" in [p["name"] for p in listing2.json()]

    res3 = client.post(f"/projects/{pid}/restore", headers=headers)
    assert res3.status_code == 200
    assert res3.json()["deleted_at"] is None

    res4 = client.post(f"/projects/{pid}/restore", headers=headers)
    assert res4.status_code == 400


# ============================================================================
# Search / filter / sort / pagination
# ============================================================================
def test_list_search_filter_sort_pagination(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    _create_project(client, headers, "Zeta Engagement", client_name="Zeta Client", engagement_type="Web")
    _create_project(client, headers, "Alpha Engagement", client_name="Alpha Client", engagement_type="Mobile")

    res = client.get("/projects/", params={"search": "Zeta"})
    names = [p["name"] for p in res.json()]
    assert "Zeta Engagement" in names

    res2 = client.get("/projects/", params={"engagement_type": "Mobile"})
    names2 = [p["name"] for p in res2.json()]
    assert "Alpha Engagement" in names2
    assert "Zeta Engagement" not in names2

    res3 = client.get("/projects/", params={"sort_by": "name", "sort_dir": "asc", "limit": 200})
    names3 = [p["name"] for p in res3.json()]
    assert names3 == sorted(names3)

    res4 = client.get("/projects/", params={"limit": 1, "offset": 0})
    assert len(res4.json()) == 1
    assert int(res4.headers["X-Total-Count"]) >= 2


def test_list_invalid_status_filter_rejected(admin_session):
    res = admin_session.get("/projects/", params={"status": "NotReal"})
    assert res.status_code == 400


# ============================================================================
# Client linkage sync
# ============================================================================
def test_create_with_client_id_syncs_client_name(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    res_client = client.post("/clients/", json={"name": "SyncTarget Co"}, headers=headers)
    assert res_client.status_code == 200
    client_id = res_client.json()["id"]

    res = client.post(
        "/projects/",
        json={
            "name": "Synced Project",
            "client_name": "ignored value",
            "client_id": client_id,
            "environment": "Prod",
            "start_date": "2026-01-01",
        },
        headers=headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["client_id"] == client_id
    assert body["client_name"] == "SyncTarget Co"


def test_create_with_invalid_client_id_rejected(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}

    res = client.post(
        "/projects/",
        json={
            "name": "Bad Client Link",
            "client_name": "x",
            "client_id": 999999,
            "environment": "Prod",
            "start_date": "2026-01-01",
        },
        headers=headers,
    )
    assert res.status_code == 400


# ============================================================================
# RBAC
# ============================================================================
def test_analyst_cannot_create_and_sees_only_assigned_projects(admin_session):
    from app.db.session import SessionLocal

    analyst_id = _make_user(SessionLocal, "proj-analyst@civvarione.com", "Analyst")

    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    assigned = _create_project(client, headers, "Assigned To Analyst")
    _create_project(client, headers, "Not Assigned To Analyst")

    client.post(
        f"/projects/{assigned['id']}/team",
        json={"user_id": analyst_id, "role_on_project": "Tester"},
        headers=headers,
    )

    client.cookies.clear()
    _login_as(client, "proj-analyst@civvarione.com")
    a_headers = {"X-CSRF-Token": _csrf(client)}

    res_create = client.post(
        "/projects/",
        json={"name": "Analyst Cannot Create", "client_name": "x", "environment": "Prod", "start_date": "2026-01-01"},
        headers=a_headers,
    )
    assert res_create.status_code == 403

    res_list = client.get("/projects/")
    assert res_list.status_code == 200
    names = [p["name"] for p in res_list.json()]
    assert "Assigned To Analyst" in names
    assert "Not Assigned To Analyst" not in names

    res_detail_assigned = client.get(f"/projects/{assigned['id']}")
    assert res_detail_assigned.status_code == 200


def test_unassigned_analyst_gets_403_on_project_workspace(admin_session):
    from app.db.session import SessionLocal

    _make_user(SessionLocal, "proj-outsider@civvarione.com", "Analyst")

    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Private Project")

    client.cookies.clear()
    _login_as(client, "proj-outsider@civvarione.com")

    res = client.get(f"/projects/{created['id']}")
    assert res.status_code == 403

    res2 = client.get(f"/projects/{created['id']}/scope")
    assert res2.status_code == 403

    res3 = client.get(f"/projects/{created['id']}/team")
    assert res3.status_code == 403


def test_project_manager_has_full_access(admin_session):
    from app.db.session import SessionLocal

    _make_user(SessionLocal, "proj-pm@civvarione.com", "Project Manager")

    admin_session.cookies.clear()
    _login_as(admin_session, "proj-pm@civvarione.com")
    pm_headers = {"X-CSRF-Token": _csrf(admin_session)}

    res = admin_session.post(
        "/projects/",
        json={"name": "PM Created Project", "client_name": "x", "environment": "Prod", "start_date": "2026-01-01"},
        headers=pm_headers,
    )
    assert res.status_code == 200, res.text

    res_list = admin_session.get("/projects/")
    assert res_list.status_code == 200


# ============================================================================
# Scope & Rules of Engagement
# ============================================================================
def test_scope_get_update_lock_blocks_further_edits(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Scope Project")
    pid = created["id"]

    res = client.get(f"/projects/{pid}/scope")
    assert res.status_code == 200
    assert res.json()["roe_locked"] is False

    res_update = client.patch(f"/projects/{pid}/scope", json={"roe_text": "Test ROE document"}, headers=headers)
    assert res_update.status_code == 200
    assert res_update.json()["roe_text"] == "Test ROE document"

    res_lock = client.post(f"/projects/{pid}/scope/lock", headers=headers)
    assert res_lock.status_code == 200
    assert res_lock.json()["roe_locked"] is True

    res_blocked = client.patch(f"/projects/{pid}/scope", json={"roe_text": "Changed after lock"}, headers=headers)
    assert res_blocked.status_code == 400

    res_unlock = client.post(f"/projects/{pid}/scope/unlock", headers=headers)
    assert res_unlock.status_code == 200
    assert res_unlock.json()["roe_locked"] is False

    res_now_allowed = client.patch(f"/projects/{pid}/scope", json={"roe_text": "Changed after unlock"}, headers=headers)
    assert res_now_allowed.status_code == 200


def test_scope_in_and_out_of_scope_assets_reuse_asset_module(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Scope Assets Project")
    pid = created["id"]

    client.post(
        "/assets/",
        json={"project_id": pid, "name": "InScopeHost", "asset_type": "Web", "identifier": "in.example", "in_scope": True},
        headers=headers,
    )
    client.post(
        "/assets/",
        json={"project_id": pid, "name": "OutOfScopeHost", "asset_type": "Web", "identifier": "out.example", "in_scope": False},
        headers=headers,
    )

    res = client.get(f"/projects/{pid}/scope")
    assert res.status_code == 200
    body = res.json()
    in_names = [a["name"] for a in body["in_scope_assets"]]
    out_names = [a["name"] for a in body["out_of_scope_assets"]]
    assert "InScopeHost" in in_names
    assert "OutOfScopeHost" in out_names


def test_scope_exceptions_add_and_remove(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Exceptions Project")
    pid = created["id"]

    res = client.post(f"/projects/{pid}/scope/exceptions", json={"description": "Client requested skipping X"}, headers=headers)
    assert res.status_code == 200
    exc_id = res.json()["id"]
    assert res.json()["created_by_username"] == "admin@civvarione.com"

    res_scope = client.get(f"/projects/{pid}/scope")
    assert len(res_scope.json()["exceptions"]) == 1

    res_delete = client.delete(f"/projects/{pid}/scope/exceptions/{exc_id}", headers=headers)
    assert res_delete.status_code == 204

    res_scope2 = client.get(f"/projects/{pid}/scope")
    assert res_scope2.json()["exceptions"] == []


# ============================================================================
# Team & Assignments
# ============================================================================
def test_team_add_update_remove_and_duplicate_rejected(admin_session):
    from app.db.session import SessionLocal

    tester_id = _make_user(SessionLocal, "team-tester@civvarione.com", "Analyst")

    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Team Project")
    pid = created["id"]

    res = client.post(f"/projects/{pid}/team", json={"user_id": tester_id, "role_on_project": "Tester"}, headers=headers)
    assert res.status_code == 200
    member_id = res.json()["id"]
    assert res.json()["username"] == "team-tester@civvarione.com"

    res_dup = client.post(f"/projects/{pid}/team", json={"user_id": tester_id, "role_on_project": "Lead"}, headers=headers)
    assert res_dup.status_code == 400

    res_bad_role = client.post(f"/projects/{pid}/team", json={"user_id": tester_id, "role_on_project": "NotARole"}, headers=headers)
    assert res_bad_role.status_code == 400

    res_update = client.patch(f"/projects/{pid}/team/{member_id}", json={"role_on_project": "Lead"}, headers=headers)
    assert res_update.status_code == 200
    assert res_update.json()["role_on_project"] == "Lead"

    res_list = client.get(f"/projects/{pid}/team")
    assert len(res_list.json()) == 1

    res_remove = client.delete(f"/projects/{pid}/team/{member_id}", headers=headers)
    assert res_remove.status_code == 204

    res_list2 = client.get(f"/projects/{pid}/team")
    assert res_list2.json() == []


def test_team_member_assigned_counts_reflect_asset_user_scoping(admin_session):
    from app.db.session import SessionLocal
    from app.models.asset_user import AssetUser

    tester_id = _make_user(SessionLocal, "team-counts@civvarione.com", "Analyst")

    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Team Counts Project")
    pid = created["id"]

    asset = client.post(
        "/assets/",
        json={"project_id": pid, "name": "CountAsset", "asset_type": "Web", "identifier": "count.example"},
        headers=headers,
    ).json()
    client.post(
        "/findings/",
        json={"asset_id": asset["id"], "title": "Count Finding", "severity": "Low", "description": "x"},
        headers=headers,
    )

    db = SessionLocal()
    db.add(AssetUser(asset_id=asset["id"], user_id=tester_id))
    db.commit()
    db.close()

    client.post(f"/projects/{pid}/team", json={"user_id": tester_id, "role_on_project": "Tester"}, headers=headers)

    res = client.get(f"/projects/{pid}/team")
    row = res.json()[0]
    assert row["assigned_assets_count"] == 1
    assert row["assigned_findings_count"] == 1


# ============================================================================
# Milestones / Timeline
# ============================================================================
def test_milestone_crud_and_validation(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Milestone Project")
    pid = created["id"]

    res = client.post(
        f"/projects/{pid}/milestones",
        json={"title": "Kickoff", "phase": "Recon", "due_date": "2026-02-01"},
        headers=headers,
    )
    assert res.status_code == 200
    mid = res.json()["id"]

    res_bad_phase = client.post(
        f"/projects/{pid}/milestones", json={"title": "Bad", "phase": "NotAPhase"}, headers=headers
    )
    assert res_bad_phase.status_code == 400

    res_update = client.patch(f"/projects/{pid}/milestones/{mid}", json={"status": "Done"}, headers=headers)
    assert res_update.status_code == 200
    assert res_update.json()["status"] == "Done"

    res_bad_status = client.patch(f"/projects/{pid}/milestones/{mid}", json={"status": "NotAStatus"}, headers=headers)
    assert res_bad_status.status_code == 400

    res_list = client.get(f"/projects/{pid}/milestones")
    assert len(res_list.json()) == 1

    res_delete = client.delete(f"/projects/{pid}/milestones/{mid}", headers=headers)
    assert res_delete.status_code == 204


# ============================================================================
# Methodology Checklist
# ============================================================================
def test_checklist_crud_and_coverage(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Checklist Project")
    pid = created["id"]

    res1 = client.post(
        f"/projects/{pid}/checklist", json={"category": "Auth", "item_text": "Test weak passwords"}, headers=headers
    )
    assert res1.status_code == 200
    item1 = res1.json()["id"]

    client.post(f"/projects/{pid}/checklist", json={"category": "Auth", "item_text": "Test session fixation"}, headers=headers)

    res_coverage_0 = client.get(f"/projects/{pid}/checklist/coverage")
    assert res_coverage_0.json()["coverage_pct"] == 0.0

    client.patch(f"/projects/{pid}/checklist/{item1}", json={"status": "Done"}, headers=headers)

    res_coverage_50 = client.get(f"/projects/{pid}/checklist/coverage")
    body = res_coverage_50.json()
    assert body["total_items"] == 2
    assert body["done_items"] == 1
    assert body["coverage_pct"] == 50.0

    res_bad_status = client.post(
        f"/projects/{pid}/checklist", json={"category": "X", "item_text": "Y", "status": "NotReal"}, headers=headers
    )
    assert res_bad_status.status_code == 400

    res_list = client.get(f"/projects/{pid}/checklist")
    assert len(res_list.json()) == 2

    res_delete = client.delete(f"/projects/{pid}/checklist/{item1}", headers=headers)
    assert res_delete.status_code == 204


def test_checklist_linked_finding_must_exist(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Checklist Link Project")
    pid = created["id"]

    res = client.post(
        f"/projects/{pid}/checklist",
        json={"category": "X", "item_text": "Y", "linked_finding_id": 999999},
        headers=headers,
    )
    assert res.status_code == 400


def test_checklist_edit_permission_pentester_convention(admin_session):
    """PRD: checklist Edit = Team Lead (+ Admin/PM baseline) OR an assigned
    Pentester (Analyst, this codebase's closest real role). An Analyst who
    is NOT assigned to the project must still be denied."""
    from app.db.session import SessionLocal

    assigned_id = _make_user(SessionLocal, "checklist-assigned@civvarione.com", "Analyst")
    _make_user(SessionLocal, "checklist-outsider@civvarione.com", "Analyst")

    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Checklist Perm Project")
    pid = created["id"]
    client.post(f"/projects/{pid}/team", json={"user_id": assigned_id, "role_on_project": "Tester"}, headers=headers)

    client.cookies.clear()
    _login_as(client, "checklist-assigned@civvarione.com")
    assigned_headers = {"X-CSRF-Token": _csrf(client)}
    res_ok = client.post(
        f"/projects/{pid}/checklist", json={"category": "Auth", "item_text": "Assigned analyst item"}, headers=assigned_headers
    )
    assert res_ok.status_code == 200

    client.cookies.clear()
    _login_as(client, "checklist-outsider@civvarione.com")
    # Outsider isn't a team member, so even reaching this endpoint 403s at
    # the project-access gate before the checklist-specific permission check.
    outsider_headers = {"X-CSRF-Token": _csrf(client)}
    res_forbidden = client.post(
        f"/projects/{pid}/checklist", json={"category": "Auth", "item_text": "Outsider item"}, headers=outsider_headers
    )
    assert res_forbidden.status_code == 403


# ============================================================================
# Comments / Collaboration
# ============================================================================
def test_comment_thread_reply_resolve_and_permissions(admin_session):
    from app.db.session import SessionLocal

    other_id = _make_user(SessionLocal, "comment-other@civvarione.com", "Analyst")

    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Comment Project")
    pid = created["id"]
    client.post(f"/projects/{pid}/team", json={"user_id": other_id, "role_on_project": "Tester"}, headers=headers)

    res = client.post(f"/projects/{pid}/comments", json={"body": "Top level comment"}, headers=headers)
    assert res.status_code == 200
    comment_id = res.json()["id"]

    res_reply = client.post(
        f"/projects/{pid}/comments", json={"body": "A reply", "parent_comment_id": comment_id}, headers=headers
    )
    assert res_reply.status_code == 200
    reply_id = res_reply.json()["id"]

    # Replying to a reply (2 levels deep) is rejected
    res_deep = client.post(
        f"/projects/{pid}/comments", json={"body": "Too deep", "parent_comment_id": reply_id}, headers=headers
    )
    assert res_deep.status_code == 400

    res_resolve = client.post(f"/projects/{pid}/comments/{comment_id}/resolve", headers=headers)
    assert res_resolve.status_code == 200
    assert res_resolve.json()["resolved_at"] is not None

    res_unresolve = client.post(f"/projects/{pid}/comments/{comment_id}/unresolve", headers=headers)
    assert res_unresolve.json()["resolved_at"] is None

    res_list = client.get(f"/projects/{pid}/comments")
    assert len(res_list.json()) == 2

    # A different assigned team member cannot edit/delete admin's comment
    client.cookies.clear()
    _login_as(client, "comment-other@civvarione.com")
    other_headers = {"X-CSRF-Token": _csrf(client)}
    res_edit_denied = client.patch(
        f"/projects/{pid}/comments/{comment_id}", json={"body": "Hijacked"}, headers=other_headers
    )
    assert res_edit_denied.status_code == 403

    res_delete_denied = client.delete(f"/projects/{pid}/comments/{comment_id}", headers=other_headers)
    assert res_delete_denied.status_code == 403

    # But the other team member CAN post their own comment
    res_own_comment = client.post(f"/projects/{pid}/comments", json={"body": "My own comment"}, headers=other_headers)
    assert res_own_comment.status_code == 200


def test_comment_author_can_edit_and_delete_own_comment(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Comment Self Edit Project")
    pid = created["id"]

    res = client.post(f"/projects/{pid}/comments", json={"body": "Original"}, headers=headers)
    comment_id = res.json()["id"]

    res_edit = client.patch(f"/projects/{pid}/comments/{comment_id}", json={"body": "Edited"}, headers=headers)
    assert res_edit.status_code == 200
    assert res_edit.json()["body"] == "Edited"

    res_delete = client.delete(f"/projects/{pid}/comments/{comment_id}", headers=headers)
    assert res_delete.status_code == 204


# ============================================================================
# Closure / Archival
# ============================================================================
def test_closure_gate_blocks_on_open_critical_and_unlocked_scope(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Closure Gate Project")
    pid = created["id"]

    asset = client.post(
        "/assets/",
        json={"project_id": pid, "name": "GateAsset", "asset_type": "Web", "identifier": "gate.example"},
        headers=headers,
    ).json()
    client.post(
        "/findings/",
        json={"asset_id": asset["id"], "title": "Blocking Finding", "severity": "Critical", "description": "x"},
        headers=headers,
    )

    res_readiness = client.get(f"/projects/{pid}/closure/readiness")
    assert res_readiness.status_code == 200
    body = res_readiness.json()
    assert body["ready"] is False
    assert body["open_critical_findings"] == 1
    assert any("Critical" in b for b in body["blockers"])
    assert any("Rules of Engagement" in b for b in body["blockers"])

    res_close = client.post(f"/projects/{pid}/close", headers=headers)
    assert res_close.status_code == 400


def test_closure_succeeds_once_gate_clears_and_reopen_works(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Closure Success Project")
    pid = created["id"]

    client.post(f"/projects/{pid}/scope/lock", headers=headers)

    res_close = client.post(f"/projects/{pid}/close", headers=headers)
    assert res_close.status_code == 200
    assert res_close.json()["status"] == "Closed"
    assert res_close.json()["closed_at"] is not None

    res_reopen = client.post(f"/projects/{pid}/reopen", headers=headers)
    assert res_reopen.status_code == 200
    assert res_reopen.json()["status"] == "Active"
    assert res_reopen.json()["closed_at"] is None

    res_reopen_again = client.post(f"/projects/{pid}/reopen", headers=headers)
    assert res_reopen_again.status_code == 400


def test_signoff_and_closure_summary(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Signoff Project", end_date="2026-03-01")
    pid = created["id"]

    res_signoff = client.post(f"/projects/{pid}/signoff", json={"note": "Client approved"}, headers=headers)
    assert res_signoff.status_code == 200

    res_readiness = client.get(f"/projects/{pid}/closure/readiness")
    assert res_readiness.json()["client_signoff_captured"] is True

    res_summary = client.get(f"/projects/{pid}/closure/summary")
    assert res_summary.status_code == 200
    body = res_summary.json()
    assert body["duration_days"] == 59
    assert "findings_by_severity" in body


# ============================================================================
# Deterministic "at risk" heuristic (not AI -- see service module docstring)
# ============================================================================
def test_at_risk_true_when_end_date_in_past_with_open_gate_findings(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "Overdue Project", start_date="2020-01-01", end_date="2020-02-01")
    pid = created["id"]

    asset = client.post(
        "/assets/",
        json={"project_id": pid, "name": "OverdueAsset", "asset_type": "Web", "identifier": "overdue.example"},
        headers=headers,
    ).json()

    res = client.get(f"/projects/{pid}")
    assert res.json()["at_risk"] is True


def test_at_risk_false_for_project_with_no_end_date(admin_session):
    client = admin_session
    headers = {"X-CSRF-Token": _csrf(client)}
    created = _create_project(client, headers, "No End Date Project")

    res = client.get(f"/projects/{created['id']}")
    assert res.json()["at_risk"] is False
