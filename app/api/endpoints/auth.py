from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import RedirectResponse
from datetime import timedelta
from typing import Any, Dict

from app.core.config import settings
from app.core.auth import authenticate_user, create_access_token
from app.core.oauth import get_google_auth_url, exchange_code_for_token, get_google_user_info
from app.db.database import get_supabase_client
from app.models.schemas import Token, UserCreate, User

router = APIRouter()

@router.post("/login", response_model=Token)
async def login_access_token(
    form_data: OAuth2PasswordRequestForm = Depends()
) -> Any:
    """
    OAuth2 compatible token login, get an access token for future requests
    """
    user = await authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=user.id, expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer"
    }

@router.post("/register", response_model=User)
async def register_user(user_in: UserCreate) -> Any:
    """
    Register a new user
    """
    supabase = get_supabase_client()
    
    try:
        # Register user with Supabase Auth
        auth_response = supabase.auth.sign_up({
            "email": user_in.email,
            "password": user_in.password,
            "options": {
                "data": {
                    "full_name": user_in.full_name,
                    "is_active": user_in.is_active,
                    "is_admin": user_in.is_admin
                }
            }
        })
        
        if not auth_response.user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User registration failed"
            )
        
        user = auth_response.user
        
        return User(
            id=user.id,
            email=user.email,
            full_name=user.user_metadata.get("full_name", ""),
            is_active=user.user_metadata.get("is_active", True),
            is_admin=user.user_metadata.get("is_admin", False),
            created_at=user.created_at,
            updated_at=user.updated_at
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Registration error: {str(e)}"
        )

@router.get("/google/login")
async def google_login(request: Request) -> Dict[str, Any]:
    """
    Generate Google OAuth login URL
    """
    redirect_uri = f"{request.base_url}api/auth/google/callback"
    auth_url = get_google_auth_url(redirect_uri)
    return {"auth_url": auth_url}

@router.get("/google/callback")
async def google_callback(request: Request, code: str) -> Any:
    """
    Handle Google OAuth callback
    """
    redirect_uri = f"{request.base_url}api/auth/google/callback"
    
    try:
        # Exchange code for tokens
        tokens = await exchange_code_for_token(code, redirect_uri)
        
        # Get user info from Google
        user_info = await get_google_user_info(tokens["access_token"])
        
        if not user_info.get("email"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not retrieve email from Google account",
            )
        
        # Check if user exists in Supabase
        supabase = get_supabase_client()
        
        # Try to sign in with Google ID token
        try:
            response = supabase.auth.sign_in_with_idp({
                "provider": "google",
                "id_token": tokens["id_token"],
            })
            user = response.user
        except Exception:
            # If user doesn't exist, create a new user
            response = supabase.auth.sign_up({
                "email": user_info["email"],
                "password": f"{settings.SECRET_KEY}_{user_info['sub']}",  # Generate a secure password
                "options": {
                    "data": {
                        "full_name": user_info.get("name", ""),
                        "is_admin": False,
                        "is_active": True,
                        "google_id": user_info["sub"],
                        "picture": user_info.get("picture", "")
                    }
                }
            })
            user = response.user
        
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Google authentication failed",
            )
        
        # Create access token
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(user.id, expires_delta=access_token_expires)
        
        # Redirect to frontend with token
        frontend_url = settings.FRONTEND_URL
        return RedirectResponse(
            url=f"{frontend_url}/auth/google-callback?token={access_token}",
            status_code=status.HTTP_302_FOUND
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Google authentication failed: {str(e)}",
        )