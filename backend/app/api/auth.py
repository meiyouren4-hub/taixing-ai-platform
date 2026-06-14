"""Authentication API -- login, token refresh."""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel
from app.core.security import create_access_token, hash_password, verify_password, get_current_user, require_auth
from app.core.audit import log_action

router = APIRouter(prefix="/auth", tags=["auth"])

# Simple in-memory user store (in production, use database)
_USERS = {
    "admin": hash_password("admin123"),
}

class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str

@router.post("/login", response_model=LoginResponse)
def login(req: LoginRequest, request: Request):
    hashed = _USERS.get(req.username)
    if not hashed or not verify_password(req.password, hashed):
        log_action("login_failed", user=req.username, resource="auth", ip_address=request.client.host if request.client else "")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    from app.core.rbac import get_user_role
    role = get_user_role(req.username)
    token = create_access_token({"sub": req.username, "role": role})
    log_action("login", user=req.username, resource="auth", ip_address=request.client.host if request.client else "", success=True)
    return LoginResponse(access_token=token, role=role)

@router.get("/me")
def me(user: dict = Depends(require_auth)):
    return {"user": user.get("sub", "unknown"), "role": user.get("role", "user")}
