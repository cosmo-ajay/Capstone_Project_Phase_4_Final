from datetime import datetime, timedelta, timezone
import os

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import UserRow, get_session

_hasher = PasswordHash.recommended()
ALGORITHM = "HS256"
TOKEN_MINUTES = 30
_bearer = HTTPBearer(auto_error=False)


def _secret() -> str:
    secret = os.getenv("NETPULSE_JWT_SECRET")
    if not secret or len(secret) < 32:
        raise RuntimeError("NETPULSE_JWT_SECRET must be set to at least 32 characters")
    return secret


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return _hasher.verify(password, password_hash)


def create_access_token(username: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {"sub": username, "role": role, "iat": now, "exp": now + timedelta(minutes=TOKEN_MINUTES)}
    return jwt.encode(payload, _secret(), algorithm=ALGORITHM)


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing token",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    session: Session = Depends(get_session),
) -> UserRow:
    if credentials is None:
        raise _unauthorized()
    try:
        payload = jwt.decode(credentials.credentials, _secret(), algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        raise _unauthorized()
    user = session.scalar(select(UserRow).where(UserRow.username == payload.get("sub")))
    if user is None or not user.is_active:
        raise _unauthorized()
    return user


def require_admin(user: UserRow = Depends(get_current_user)) -> UserRow:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required")
    return user
