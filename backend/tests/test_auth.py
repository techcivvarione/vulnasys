"""
Auth regression tests -- covers the Section 6.1 / 17.1 fixes:
JSON-body login, role-shape consistency, CSRF issuance, and the
must-set-password flow actually being reachable end to end. Uses its own
client per test (not a shared session-scoped one) so logging in as
different accounts in different tests can never leak cookie state between
them.
"""

from tests.conftest import ADMIN_TEST_PASSWORD


def test_login_rejects_wrong_domain(client):
    res = client.post(
        "/auth/login",
        json={"email": "someone@gmail.com", "password": "whatever"},
    )
    assert res.status_code == 401


def test_login_rejects_wrong_password(client):
    res = client.post(
        "/auth/login",
        json={"email": "admin@civvarione.com", "password": "definitely-wrong"},
    )
    assert res.status_code == 401


def test_login_accepts_json_body_not_query_params(client):
    """
    Regression test for CWE-598: login must read credentials from the
    request body. A request with credentials only in the query string
    (and an empty/garbage body) must NOT succeed.
    """
    res = client.post(
        f"/auth/login?email=admin@civvarione.com&password={ADMIN_TEST_PASSWORD}",
        json={},
    )
    assert res.status_code in (401, 422), (
        "login must not authenticate based on query-string credentials; "
        "it must require a JSON body"
    )


def test_me_returns_role_as_plain_string(admin_session):
    """
    Regression test for the role-shape bug: /auth/me previously returned
    the raw SQLAlchemy Role relationship object while
    /auth/admin/users returned role as a string, and frontend components
    disagreed about which shape to expect (breaking the Admin nav link).
    Both must now return role as a string.
    """
    res = admin_session.get("/auth/me")
    assert res.status_code == 200
    body = res.json()
    assert isinstance(body["role"], str)
    assert body["role"] == "Admin"


def test_admin_users_list_also_returns_role_as_string(admin_session):
    res = admin_session.get("/auth/admin/users")
    assert res.status_code == 200
    for u in res.json():
        assert isinstance(u["role"], str)


def test_set_password_flow_is_reachable(client):
    """
    Regression test for the login/set-password deadlock: a fresh account
    (must_set_password=True) must be able to log in with its temporary
    password and then successfully reach /auth/set-password using the
    session that login just gave it. Uses its own throwaway account
    (not the shared admin) and its own client (not admin_session) so it
    can't disturb any other test's session state.
    """
    from app.db.session import SessionLocal
    from app.models.user import User
    from app.models.role import Role
    from app.core.security import hash_password

    db = SessionLocal()
    role = db.query(Role).filter(Role.name == "Analyst").first()
    db.add(
        User(
            username="freshuser@civvarione.com",
            email="freshuser@civvarione.com",
            password_hash=hash_password("Temp-Pw-1!"),
            role_id=role.id,
            must_set_password=True,
        )
    )
    db.commit()
    db.close()

    res = client.post(
        "/auth/login",
        json={"email": "freshuser@civvarione.com", "password": "Temp-Pw-1!"},
    )
    assert res.status_code == 200
    assert res.json()["must_set_password"] is True

    csrf = client.cookies.get("vulnasys_csrf")
    res = client.post(
        "/auth/set-password",
        json={"new_password": "Brand-New-Pw-1!"},
        headers={"X-CSRF-Token": csrf},
    )
    assert res.status_code == 200

    # Old temp password should no longer work.
    res = client.post(
        "/auth/login",
        json={"email": "freshuser@civvarione.com", "password": "Temp-Pw-1!"},
    )
    assert res.status_code == 401

    # New password should work.
    res = client.post(
        "/auth/login",
        json={"email": "freshuser@civvarione.com", "password": "Brand-New-Pw-1!"},
    )
    assert res.status_code == 200
    assert res.json()["must_set_password"] is False
