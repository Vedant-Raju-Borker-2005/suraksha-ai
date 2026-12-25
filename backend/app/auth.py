"""JWT authentication and role-based access control utilities."""

from datetime import datetime, timedelta, timezone
from typing import Optional
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from .config import settings
from .schemas import RoleType


security = HTTPBearer(auto_error=False)


def create_access_token(username: str, role: RoleType) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": username,
        "role": role,
        "exp": expire,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        ) from exc


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> dict:
    """Return authenticated user context, or local-operator context if admin auth is optional."""
    if credentials is None:
        if settings.require_auth_for_admin:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required",
            )
        return {"username": "local-operator", "role": "authority", "authenticated": False}
    payload = decode_token(credentials.credentials)
    return {
        "username": payload.get("sub", "unknown"),
        "role": payload.get("role", "viewer"),
        "authenticated": True,
    }


def require_role(*allowed_roles: RoleType):
    """Dependency enforcing role membership when authentication is active or required."""

    def _checker(user: dict = Depends(get_current_user)) -> dict:
        if settings.require_auth_for_admin and user["role"] not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user['role']}' lacks permission for this action",
            )
        if user.get("authenticated") and user["role"] not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user['role']}' lacks permission for this action",
            )
        return user

    return _checker

