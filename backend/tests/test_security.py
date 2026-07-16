"""
Regression tests for the two hardcoded-credential findings from the audit
(Section 2.1 / 6.1): argon2 hashing must actually work (it previously
crashed on a clean install because argon2-cffi wasn't declared as a
dependency), and no account may ever be created with a hardcoded
password.
"""

from app.core.security import hash_password, verify_password


def test_argon2_hashing_works():
    """
    Regression test for the missing argon2-cffi dependency: a clean
    `pip install -r requirements.txt` used to install successfully and
    then crash on the first hash_password() call with a Passlib
    MissingBackendError. If this test can even import and run,
    argon2-cffi is present and wired correctly.
    """
    hashed = hash_password("SomeRandomPassword123!")
    assert hashed.startswith("$argon2")
    assert verify_password("SomeRandomPassword123!", hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_bootstrap_admin_has_no_hardcoded_password(admin_session):
    """
    The old hardcoded "Admin@123" password must not work against the
    bootstrap admin account under any circumstances.
    """
    from app.db.session import SessionLocal
    from app.models.user import User

    db = SessionLocal()
    admin = db.query(User).filter(User.email == "admin@civvarione.com").first()
    assert verify_password("Admin@123", admin.password_hash) is False
    db.close()


def test_new_users_get_random_passwords_not_a_fixed_default(admin_session):
    client = admin_session
    csrf = client.cookies.get("vulnasys_csrf")

    res1 = client.post(
        "/auth/admin/create-user",
        json={"email": "randpw1@civvarione.com", "role": "Analyst"},
        headers={"X-CSRF-Token": csrf},
    )
    res2 = client.post(
        "/auth/admin/create-user",
        json={"email": "randpw2@civvarione.com", "role": "Analyst"},
        headers={"X-CSRF-Token": csrf},
    )
    assert res1.status_code == 200
    assert res2.status_code == 200
    pw1 = res1.json()["temporary_password"]
    pw2 = res2.json()["temporary_password"]
    assert pw1 != pw2
    assert len(pw1) >= 16
