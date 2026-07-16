"""
Test configuration. Points the app at a throwaway SQLite file for the
duration of the test session (set via env vars before app.main is ever
imported, since Settings() reads the environment once at import time).

This is the first automated test coverage this project has had -- the
audit found zero test files despite @testing-library/react-equivalent
tooling (pytest, in this case) not even being a listed dependency.
Coverage here is deliberately focused on the highest-risk regressions
found during the Phase 1 audit and fix pass, not exhaustive coverage of
every endpoint.
"""

import os
import tempfile

import pytest

# Must happen before importing anything under `app` -- Settings() reads
# these once, at import time.
_TEST_DB_FD, _TEST_DB_PATH = tempfile.mkstemp(suffix=".db")
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH}"
os.environ["ENVIRONMENT"] = "development"
os.environ["CSRF_ENFORCE"] = "false"
os.environ["RATE_LIMIT_ENFORCE"] = "false"
os.environ["COOKIE_SECURE"] = "false"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

ADMIN_TEST_PASSWORD = "Real-Admin-Password-1!"


@pytest.fixture(scope="session", autouse=True)
def _bootstrap_once():
    """
    The app's own startup (import of app.main, above) already ran
    migrations and created the bootstrap admin. Here we just fix its
    password to a known value, once, for the whole test session -- pure
    fixture setup, not a code path under test (the set-password *flow*
    itself is exercised explicitly in test_auth.py::
    test_set_password_flow_is_reachable using a separate account).
    """
    from app.db.session import SessionLocal
    from app.models.user import User
    from app.core.security import hash_password

    db = SessionLocal()
    admin = db.query(User).filter(User.email == "admin@civvarione.com").first()
    assert admin is not None, "bootstrap admin should exist after app startup"
    admin.password_hash = hash_password(ADMIN_TEST_PASSWORD)
    admin.must_set_password = False
    db.commit()
    db.close()


@pytest.fixture
def client():
    """
    Function-scoped: every test gets its own TestClient (and therefore
    its own cookie jar), so logging in as a different user in one test
    can never bleed into another test's session. The underlying database
    is shared across the whole session (it's the point of this fixture
    split) -- tests use unique names/emails per test to avoid colliding
    with each other's data.
    """
    with TestClient(app) as c:
        yield c


@pytest.fixture
def admin_session(client):
    """A client already logged in as the (real-password) admin."""
    res = client.post(
        "/auth/login",
        json={"email": "admin@civvarione.com", "password": ADMIN_TEST_PASSWORD},
    )
    assert res.status_code == 200
    assert res.json()["must_set_password"] is False
    return client
