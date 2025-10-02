from fastapi import APIRouter, Depends, HTTPException, status
from typing import Any, List

from app.api.deps import get_current_active_user, get_current_active_admin
from app.db.database import get_supabase_client, get_supabase_admin_client
from app.models.schemas import User, UserUpdate

router = APIRouter()

@router.get("/me", response_model=User)
async def read_user_me(
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    Get current user
    """
    return current_user

@router.put("/me", response_model=User)
async def update_user_me(
    user_in: UserUpdate,
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    Update current user
    """
    supabase = get_supabase_client()
    
    try:
        # Update user metadata
        update_data = {}
        if user_in.full_name is not None:
            update_data["full_name"] = user_in.full_name
        if user_in.is_active is not None:
            update_data["is_active"] = user_in.is_active
            
        if update_data:
            response = supabase.auth.update_user({
                "data": update_data
            })
            
            if not response.user:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Failed to update user"
                )
            
            user = response.user
            
            return User(
                id=user.id,
                email=user.email,
                full_name=user.user_metadata.get("full_name", ""),
                is_active=user.user_metadata.get("is_active", True),
                is_admin=user.user_metadata.get("is_admin", False),
                created_at=user.created_at,
                updated_at=user.updated_at
            )
        
        # If only password needs to be updated
        if user_in.password:
            response = supabase.auth.update_user({
                "password": user_in.password
            })
            
            if not response.user:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Failed to update password"
                )
            
            user = response.user
            
            return User(
                id=user.id,
                email=user.email,
                full_name=user.user_metadata.get("full_name", ""),
                is_active=user.user_metadata.get("is_active", True),
                is_admin=user.user_metadata.get("is_admin", False),
                created_at=user.created_at,
                updated_at=user.updated_at
            )
        
        return current_user
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Update error: {str(e)}"
        )

@router.get("/{user_id}", response_model=User)
async def read_user_by_id(
    user_id: str,
    current_user: User = Depends(get_current_active_admin)
) -> Any:
    """
    Get a specific user by id (admin only)
    """
    supabase_admin = get_supabase_admin_client()
    
    try:
        # Get user by ID using admin client
        response = supabase_admin.auth.admin.get_user_by_id(user_id)
        
        if not response.user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        user = response.user
        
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
            detail=f"Error retrieving user: {str(e)}"
        )