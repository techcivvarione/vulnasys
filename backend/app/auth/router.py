from fastapi import APIRouter, Depends, Response, HTTPException, Request
from sqlalchemy.orm import Session as DBSession
from pydantic import BaseModel
from typing import List

from app.models.role import Role 
from app.models.user import User
from app.auth.service import (
    create_session,
    delete_session,
)
from app.auth.deps import get_db, get_current_user, get_optional_current_user
from app.core.security import verify_password, hash_password
from app.core.config import (
    SESSION_COOKIE_NAME,
    COOKIE_HTTPONLY,
    COOKIE_SECURE,
    COOKIE_SAMESITE,
)
from app.db.bootstrap import (
    DEFAULT_ADMIN_PASSWORD,
    ensure_default_roles,
    find_role_case_insensitive,
    users_exist,
)

router = APIRouter(prefix="/auth", tags=["auth"])


# =========================
# REQUEST MODELS
# =========================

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



# =========================
# LOGIN (EMAIL ONLY)
# =========================

@router.post("/login")
def login(
    email: str,
    password: str,
    response: Response,
    db: DBSession = Depends(get_db),
):
    email = email.lower()

    # enforce civvarione domain
    if not email.endswith("@civvarione.com"):
        raise HTTPException(status_code=401, detail="Invalid email domain")

    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # block login if password not set
    if user.must_set_password:
        raise HTTPException(
            status_code=403,
            detail={"code": "PASSWORD_NOT_SET"},
        )

    if not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    session_id = create_session(db, user.id)

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_id,
        httponly=COOKIE_HTTPONLY,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
    )

    return {"message": "Login successful"}


# =========================
# ADMIN → CREATE USER
# =========================

@router.post("/admin/create-user")
def create_user(
    data: CreateUserRequest,
    db: DBSession = Depends(get_db),
    current_user=Depends(get_optional_current_user),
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

    user = User(
        username=email,
        email=email,
        password_hash=(
            hash_password(DEFAULT_ADMIN_PASSWORD)
            if is_bootstrap_admin
            else ""
        ),
        role_id=role.id,
        must_set_password=not is_bootstrap_admin,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "message": (
            "Bootstrap admin created"
            if is_bootstrap_admin
            else "User created"
        ),
        "id": user.id,
        "email": user.email,
        "role": role.name,
        "must_set_password": user.must_set_password,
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

    user.role_id = role.id
    db.commit()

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
    session_id = request.cookies.get(SESSION_COOKIE_NAME)

    if session_id:
        delete_session(db, session_id)

    response.delete_cookie(SESSION_COOKIE_NAME)
    return {"message": "Logged out"}


# =========================
# CURRENT USER
# =========================

@router.get("/me")
def read_me(user=Depends(get_current_user)):
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "must_set_password": user.must_set_password,
    }


# =========================
# CHANGE PASSWORD (EXISTING USERS)
# =========================

@router.post("/change-password")
def change_password(
    data: ChangePasswordRequest,
    db: DBSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    # verify current password
    if not verify_password(data.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Invalid current password")

    # update password
    current_user.password_hash = hash_password(data.new_password)
    db.commit()

    return {"message": "Password updated successfully"}

@router.post("/set-password")
def set_password(
    data: SetPasswordRequest,
    response: Response,
    db: DBSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    # allow only if password not set yet
    if not current_user.must_set_password:
        raise HTTPException(
            status_code=400,
            detail="Password already set",
        )

    # set password
    current_user.password_hash = hash_password(data.new_password)
    current_user.must_set_password = 0
    db.commit()

    # create session
    session_id = create_session(db, current_user.id)

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_id,
        httponly=COOKIE_HTTPONLY,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
    )

    return {"message": "Password set successfully"}

