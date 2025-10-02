from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import Any, List, Optional
from uuid import UUID

from app.api.deps import get_current_active_user, get_current_active_admin
from app.db.database import get_supabase_client
from app.models.schemas import Scheme, SchemeCreate, SchemeUpdate, User, SchemeType

router = APIRouter()

@router.post("/", response_model=Scheme)
async def create_scheme(
    scheme_in: SchemeCreate,
    current_user: User = Depends(get_current_active_admin)
) -> Any:
    """
    Create new scheme (admin only)
    """
    supabase = get_supabase_client()
    
    try:
        data = scheme_in.dict()
        response = supabase.table("schemes").insert(data).execute()
        
        if not response.data or len(response.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create scheme"
            )
        
        return response.data[0]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error creating scheme: {str(e)}"
        )

@router.get("/", response_model=List[Scheme])
async def read_schemes(
    skip: int = 0,
    limit: int = 100,
    type: Optional[SchemeType] = None,
    is_active: Optional[bool] = None,
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    Retrieve schemes with optional filtering
    """
    supabase = get_supabase_client()
    
    try:
        # Build query
        query = supabase.table("schemes").select("*")
        
        # Apply filters
        if type:
            query = query.eq("type", type)
        if is_active is not None:
            query = query.eq("is_active", is_active)
            
        # Apply pagination
        query = query.range(skip, skip + limit - 1)
        
        # Execute query
        response = query.execute()
        
        if not response.data:
            return []
            
        return response.data
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error retrieving schemes: {str(e)}"
        )

@router.get("/{scheme_id}", response_model=Scheme)
async def read_scheme(
    scheme_id: UUID,
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    Get specific scheme by ID
    """
    supabase = get_supabase_client()
    
    try:
        response = supabase.table("schemes").select("*").eq("id", str(scheme_id)).execute()
        
        if not response.data or len(response.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Scheme not found"
            )
            
        return response.data[0]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error retrieving scheme: {str(e)}"
        )

@router.put("/{scheme_id}", response_model=Scheme)
async def update_scheme(
    scheme_id: UUID,
    scheme_in: SchemeUpdate,
    current_user: User = Depends(get_current_active_admin)
) -> Any:
    """
    Update a scheme (admin only)
    """
    supabase = get_supabase_client()
    
    try:
        # Check if scheme exists
        check_response = supabase.table("schemes").select("*").eq("id", str(scheme_id)).execute()
        
        if not check_response.data or len(check_response.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Scheme not found"
            )
        
        # Update scheme
        data = {k: v for k, v in scheme_in.dict(exclude_unset=True).items() if v is not None}
        response = supabase.table("schemes").update(data).eq("id", str(scheme_id)).execute()
        
        if not response.data or len(response.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to update scheme"
            )
            
        return response.data[0]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error updating scheme: {str(e)}"
        )