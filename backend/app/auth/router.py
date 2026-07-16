from fastapi import APIRouter, Depends, Response, HTTPException, Request
from sqlalchemy.orm import Session as DBSession
from pydantic import BaseModel, EmailStr
from typing import List

from app.models.role import Role
from app.models.user import User
from app.auth.service import (
    create_session,
    delete_session,
)
from app.auth.deps import get_db, get_current_user, get_optional_current_user
from app.core.security import verify_password, hash_password, generate_temporary_password
from app.core.config import settings
from app.core.csrf import generate_csrf_token, set_csrf_cookie, verify_csrf
from app.core.rate_limit import limiter
from app.core.audit import record_audit_event
from app.db.bootstrap import (
    ensure_default_roles,
    find_role_case_insensitive,
    users_exist,
)

router = APIRouter(prefix="/auth", tags=["auth"])


# =========================
# REQUEST / RESPONSE MODELS
# =========================

class LoginRequest(BaseModel):
    email: str
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class CreateUserRequest(BaseModel):
    email: str
    role: str


class SetPasswordRequest(BaseModel):
    new_password: str


class UserResponse(BaseModel):
    id: int
    email: str
    role: str
    must_set_password: bool


class UpdateUserRoleRequest(BaseModel):
    role: str


class MeResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    must_set_password: bool


# =========================
# LOGIN (EMAIL ONLY)
# =========================
# Fix (audit Section 6.1 / 17.1): credentials now travel as a JSON request
# body instead of URL query parameters, so they never end up in access
# logs, proxy logs, or browser history.

@router.post("/login")
@limiter.limit(settings.RATE_LIMIT_LOGIN)
def login(
    request: Request,
    payload: LoginRequest,
    response: Response,
    db: DBSession = Depends(get_db),
):
    email = payload.email.lower()
    password = payload.password

    # enforce civvarione domain
    if not email.endswith("@civvarione.com"):
        raise HTTPException(status_code=401, detail="Invalid email domain")

    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.password_hash):
        record_audit_event(
            db,
            actor_user_id=user.id if user else None,
            action="auth.login_failed",
            metadata={"email": email},
            ip_address=request.client.host if request.client else None,
        )
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Fix: previously a must_set_password account was blocked from logging
    # in at all *before* its password was ever checked -- which meant there
    # was no way to reach /auth/set-password (it requires an authenticated
    # session) for any account created through the normal invite flow,
    # including the bootstrap admin. Now: verify credentials first: if they
    # match the (temporary) password, log the user in and let the frontend
    # branch on must_set_password to force the password-change screen.
    session_id = create_session(db, user.id)

    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=session_id,
        httponly=settings.COOKIE_HTTPONLY,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )
    set_csrf_cookie(response, generate_csrf_token())

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="auth.login_success",
        ip_address=request.client.host if request.client else None,
    )

    return {"message": "Login successful", "must_set_password": user.must_set_password}


# =========================
# ADMIN → CREATE USER
# =========================

@router.post("/admin/create-user")
def create_user(
    data: CreateUserRequest,
    db: DBSession = Depends(get_db),
    current_user=Depends(get_optional_current_user),
    _csrf=Depends(verify_csrf),
):
    ensure_default_roles(db)
    is_first_user = not users_exist(db)

    if is_first_user:
        if data.role.lower() != "admin":
            raise HTTPException(
                status_code=400,
                detail="The first user must be an admin",
            )
    else:
        if not current_user:
            raise HTTPException(status_code=401, detail="Not authenticated")
        if current_user.role.name != "Admin":
            raise HTTPException(status_code=403, detail="Forbidden")

    email = data.email.lower()

    if not email.endswith("@civvarione.com"):
        raise HTTPException(status_code=400, detail="Invalid email domain")

    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=400, detail="User already exists")

    role = find_role_case_insensitive(db, data.role)
    if not role:
        raise HTTPException(status_code=400, detail="Invalid role")

    is_bootstrap_admin = is_first_user and role.name == "Admin"

    # Fix (audit Section 6.1): no hardcoded password. Every account --
    # bootstrap admin or regular invite -- gets a random temporary password
    # and must set a real one on first login.
    temporary_password = generate_temporary_password()

    user = User(
        username=email,
        email=email,
        password_hash=hash_password(temporary_password),
        role_id=role.id,
        must_set_password=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    record_audit_event(
        db,
        actor_user_id=current_user.id if current_user else None,
        action="user.create",
        resource_type="user",
        resource_id=user.id,
        metadata={"email": user.email, "role": role.name, "bootstrap": is_bootstrap_admin},
    )

    return {
        "message": (
            "Bootstrap admin created" if is_bootstrap_admin else "User created"
        ),
        "id": user.id,
        "email": user.email,
        "role": role.name,
        "must_set_password": user.must_set_password,
        # Returned once, over an authenticated HTTPS connection, to the
        # admin who just created this account -- there is no email/SMS
        # delivery mechanism yet (Phase 2). The admin is responsible for
        # relaying it to the new user out of band.
        "temporary_password": temporary_password,
    }


@router.get("/admin/users", response_model=List[UserResponse])
def list_users(
    db: DBSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if current_user.role.name != "Admin":
        raise HTTPException(status_code=403, detail="Forbidden")

    users = (
        db.query(User)
        .join(Role)
        .all()
    )

    return [
        {
            "id": u.id,
            "email": u.email,
            "role": u.role.name,
            "must_set_password": u.must_set_password,
        }
        for u in users
    ]


@router.patch("/admin/users/{user_id}/role")
def update_user_role(
    user_id: int,
    data: UpdateUserRoleRequest,
    db: DBSession = Depends(get_db),
    current_user=Depends(get_current_user),
    _csrf=Depends(verify_csrf),
):
    # Admin only
    if current_user.role.name != "Admin":
        raise HTTPException(status_code=403, detail="Forbidden")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    role = find_role_case_insensitive(db, data.role)
    if not role:
        raise HTTPException(status_code=400, detail="Invalid role")

    old_role = user.role.name
    user.role_id = role.id
    db.commit()

    record_audit_event(
        db,
        actor_user_id=current_user.id,
        action="user.role_change",
        resource_type="user",
        resource_id=user.id,
        metadata={"old_role": old_role, "new_role": role.name},
    )

    return {
        "message": "Role updated successfully",
        "user_id": user.id,
        "new_role": role.name,
    }


# =========================
# LOGOUT
# =========================

@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    db: DBSession = Depends(get_db),
):
    session_id = request.cookies.get(settings.SESSION_COOKIE_NAME)

    if session_id:
        delete_session(db, session_id)

    response.delete_cookie(settings.SESSION_COOKIE_NAME)
    response.delete_cookie(settings.CSRF_COOKIE_NAME)
    return {"message": "Logged out"}


# =========================
# CURRENT USER
# =========================
# Fix (audit Section 3.2 / 8.1): this previously returned the raw
# SQLAlchemy `role` relationship object with no response_model, while
# /auth/admin/users returned role as a plain string via UserResponse.
# Frontend components disagreed about which shape to expect, and the
# Sidebar's Admin-only nav link never reliably rendered as a result. Now
# both endpoints return role as a string, consistently.

@router.get("/me", response_model=MeResponse)
def read_me(user=Depends(get_current_user)):
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "role": user.role.name,
        "must_set_password": user.must_set_password,
    }


# =========================
# CHANGE PASSWORD (EXISTING USERS)
# =========================

@router.post("/change-password")
@limiter.limit(settings.RATE_LIMIT_PASSWORD)
def change_password(
    request: Request,
    data: ChangePasswordRequest,
    db: DBSession = Depends(get_db),
    current_user=Depends(get_current_user),
    _csrf=Depends(verify_csrf),
):
    if not verify_password(data.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Invalid current password")

    current_user.password_hash = hash_password(data.new_password)
    db.commit()

    record_audit_event(
        db,
        actor_user_id=current_user.id,
        action="auth.password_change",
    )

    return {"message": "Password updated successfully"}


@router.post("/set-password")
@limiter.limit(settings.RATE_LIMIT_PASSWORD)
def set_password(
    request: Request,
    data: SetPasswordRequest,
    response: Response,
    db: DBSession = Depends(get_db),
    current_user=Depends(get_current_user),
    _csrf=Depends(verify_csrf),
):
    if not current_user.must_set_password:
        raise HTTPException(
            status_code=400,
            detail="Password already set",
        )

    current_user.password_hash = hash_password(data.new_password)
    current_user.must_set_password = False
    db.commit()

    session_id = create_session(db, current_user.id)

    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=session_id,
        httponly=settings.COOKIE_HTTPONLY,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )
    set_csrf_cookie(response, generate_csrf_token())

    record_audit_event(
        db,
        actor_user_id=current_user.id,
        action="auth.password_set",
    )

    return {"message": "Password set successfully"}
