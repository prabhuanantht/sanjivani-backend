from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from pydantic import ValidationError
from typing import Generator, Optional

from app.core.config import settings
from app.core.auth import get_current_user
from app.db.database import get_supabase_client, get_supabase_admin_client
from app.models.schemas import TokenPayload, User

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_PREFIX}/auth/login"
)

# Optional auth for development
security = HTTPBearer(auto_error=False)

async def get_current_active_user(
    token: str = Depends(oauth2_scheme)
) -> User:
    """
    Get current active user from JWT token
    """
    try:
        user = await get_current_user(token)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        if not user.user_metadata.get("is_active", True):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Inactive user"
            )
        
        return User(
            id=user.id,
            email=user.email,
            full_name=user.user_metadata.get("full_name", ""),
            is_active=user.user_metadata.get("is_active", True),
            is_admin=user.user_metadata.get("is_admin", False),
            created_at=user.created_at,
            updated_at=user.updated_at
        )
    except (JWTError, ValidationError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

async def get_current_active_admin(
    current_user: User = Depends(get_current_active_user),
) -> User:
    """
    Get current active admin user
    """
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user

async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[User]:
    """
    Get current user if token is provided, otherwise return None
    For development mode where authentication is optional
    """
    if not credentials or not credentials.credentials:
        return None
    
    try:
        user = await get_current_user(credentials.credentials)
        if not user:
            return None
            
        return User(
            id=user.id,
            email=user.email or "",
            full_name=user.user_metadata.get("full_name", ""),
            is_active=user.user_metadata.get("is_active", True),
            is_admin=user.user_metadata.get("is_admin", False),
            created_at=user.created_at,
            updated_at=user.updated_at
        )
    except Exception:
        return None