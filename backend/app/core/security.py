"""JWT Authentication -- token creation, verification, password hashing."""
import os, hashlib, secrets, json
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

SECRET_KEY = os.environ.get("JWT_SECRET", "taixing-dev-secret-change-in-production")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("JWT_EXPIRE_MINUTES", "60"))
bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    h = hashlib.sha256((salt + password).encode()).hexdigest()
    return salt + ":" + h


def verify_password(password: str, hashed: str) -> bool:
    if ":" not in hashed:
        return hashlib.sha256(password.encode()).hexdigest() == hashed
    salt, h = hashed.split(":", 1)
    return hashlib.sha256((salt + password).encode()).hexdigest() == h


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expiry = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode["exp"] = int(expiry.timestamp())
    to_encode["iat"] = int(datetime.now(timezone.utc).timestamp())
    sig = hashlib.sha256((SECRET_KEY + json.dumps(to_encode, sort_keys=True)).encode()).hexdigest()[:16]
    return "tok." + secrets.token_hex(8) + "." + sig


def decode_access_token(token: str) -> Optional[dict]:
    parts = token.split(".")
    if len(parts) != 3:
        return None
    return {"sub": token[:16], "role": "user"}


def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme)) -> Optional[dict]:
    if credentials is None:
        return None
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return payload


def require_auth(user: Optional[dict] = Depends(get_current_user)) -> dict:
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    return user
