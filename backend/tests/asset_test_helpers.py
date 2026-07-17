"""
Shared helpers for the Module 4 (Assets) test files
(test_assets_core.py, test_asset_technologies.py, etc). Pulled into one
module -- rather than copy-pasted into every one of the ~9 Module 4 test
files the way _make_user/_login_as are duplicated in
test_projects.py/test_clients.py/test_dashboard.py -- specifically because
Module 4's own standing rule is "avoid God files / favor composition";
duplicating this block nine times would work against that.
"""
from app.core.security import hash_password

TEMP_PASSWORD = "Temp-Pw-1!"


def csrf(client):
    return client.cookies.get("vulnasys_csrf")


def make_user(db_session_factory, email, role_name, username=None):
    from app.models.user import User
    from app.models.role import Role

    db = db_session_factory()
    role = db.query(Role).filter(Role.name == role_name).first()
    user = User(
        username=username or email,
        email=email,
        password_hash=hash_password(TEMP_PASSWORD),
        role_id=role.id,
        must_set_password=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    user_id = user.id
    db.close()
    return user_id


def login_as(client, email, password=TEMP_PASSWORD):
    res = client.post("/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return client


def create_project(client, headers, name, **kwargs):
    payload = {
        "name": name,
        "client_name": kwargs.pop("client_name", "Asset Test Client"),
        "environment": kwargs.pop("environment", "Prod"),
        "start_date": kwargs.pop("start_date", "2026-01-01"),
        **kwargs,
    }
    res = client.post("/projects/", json=payload, headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


def create_asset(client, headers, project_id, name, **kwargs):
    payload = {
        "project_id": project_id,
        "name": name,
        "asset_type": kwargs.pop("asset_type", "Web"),
        "identifier": kwargs.pop("identifier", "10.0.0.1"),
        **kwargs,
    }
    res = client.post("/assets/", json=payload, headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


def assign_asset(db_session_factory, asset_id, user_id):
    """Grants a non-full-access user (e.g. Analyst) read access to an
    asset via AssetUser -- the same join table Findings already uses."""
    from app.models.asset_user import AssetUser

    db = db_session_factory()
    db.add(AssetUser(asset_id=asset_id, user_id=user_id))
    db.commit()
    db.close()
