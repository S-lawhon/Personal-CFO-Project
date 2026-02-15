"""API dependencies for authentication and authorization."""

from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from config.settings import settings
from src.services.rbac import RBACService

security = HTTPBearer()
rbac_service = RBACService()


def create_access_token(user_id: str, role: str) -> str:
    """Create a JWT access token."""
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": user_id, "role": role, "exp": expire}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_token(token: str) -> dict:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        return payload
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
        ) from e


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """Extract current user from JWT token."""
    payload = decode_token(credentials.credentials)
    return {
        "user_id": payload.get("sub"),
        "role": payload.get("role"),
    }


def require_permission(permission: str):
    """Dependency factory that checks for a specific permission."""

    async def check_perm(current_user: dict = Depends(get_current_user)) -> dict:
        if not rbac_service.check_permission(current_user["role"], permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions: {permission} required",
            )
        return current_user

    return check_perm


def require_entity_access(entity_key: str):
    """Dependency factory that checks entity-level access."""

    async def check_access(current_user: dict = Depends(get_current_user)) -> dict:
        allowed = rbac_service.get_entity_access(current_user["role"])
        if entity_key not in allowed and "lasi" not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"No access to entity: {entity_key}",
            )
        return current_user

    return check_access
