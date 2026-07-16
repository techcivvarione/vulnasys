#!/usr/bin/env python3
"""
READ-ONLY. Lists users (id, username, email, role name, must_set_password).
Never prints password_hash. Makes no writes.

Usage (from backend/):
    python list_users.py
"""

from app.db.session import SessionLocal
from app.models.user import User
from app.models.role import Role

def main():
    db = SessionLocal()
    try:
        rows = (
            db.query(User.id, User.username, User.email, Role.name, User.must_set_password)
            .join(Role, User.role_id == Role.id)
            .order_by(User.id)
            .all()
        )
        for r in rows:
            print(f"id={r[0]!r:>4}  username={r[1]!r:<30}  email={r[2]!r:<30}  role={r[3]!r:<15}  must_set_password={r[4]!r}")
    finally:
        db.close()

if __name__ == "__main__":
    main()
