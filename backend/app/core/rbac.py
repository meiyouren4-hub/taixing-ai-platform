"""RBAC -- Role-Based Access Control."""
import functools
from typing import List, Optional
from fastapi import Depends, HTTPException, status
from app.core.security import get_current_user

ROLES = {
    "admin": {"priority": 100, "permissions": ["*"]},
    "editor": {"priority": 50, "permissions": ["read", "write", "chat", "world_tick"]},
    "viewer": {"priority": 10, "permissions": ["read"]},
    "user": {"priority": 20, "permissions": ["read", "chat"]},
}

USER_ROLES = {
    "admin": "admin",
    "editor": "editor",
}


def get_user_role(username: str) -> str:
    return USER_ROLES.get(username, "user")


def has_permission(user: dict, permission: str) -> bool:
    role = user.get("role", "user")
    role_config = ROLES.get(role, ROLES["user"])
    if "*" in role_config["permissions"]:
        return True
    return permission in role_config["permissions"]


def require_permission(permission: str):
    """Decorator: require a specific permission."""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            user = kwargs.get("user") or next(
                (v for v in kwargs.values() if isinstance(v, dict) and "role" in v),
                None,
            )
            if user is None:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
            if not has_permission(user, permission):
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Permission denied: {permission}")
            return func(*args, **kwargs)
        return wrapper
    return decorator
