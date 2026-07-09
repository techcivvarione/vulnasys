from fastapi import Depends, HTTPException
from app.models.user import User
from app.auth.deps import get_current_user

def require_role(*allowed_roles: str):
    def checker(user: User = Depends(get_current_user)):
        if user.role.name not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail="Insufficient permissions"
            )
        return user
    return checker