from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import Any, List, Optional
from uuid import UUID

from app.api.deps import get_current_active_user
from app.db.database import get_supabase_client
from app.models.schemas import ForestRight, ForestRightCreate, ForestRightUpdate, User, ForestRightStatus

router = APIRouter()

@router.post("/", response_model=ForestRight)
async def create_forest_right(
    forest_right_in: ForestRightCreate,
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    Create new forest right claim
    """
    supabase = get_supabase_client()
    
    try:
        # Create forest right with applicant ID set to current user
        data = forest_right_in.dict()
        data["applicant_id"] = str(current_user.id)
        data["location"] = data["location"].dict()  # Convert location to dict for storage
        
        response = supabase.table("forest_rights").insert(data).execute()
        
        if not response.data or len(response.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create forest right claim"
            )
        
        return response.data[0]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error creating forest right: {str(e)}"
        )

@router.get("/", response_model=List[ForestRight])
async def read_forest_rights(
    skip: int = 0,
    limit: int = 100,
    status: Optional[ForestRightStatus] = None,
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    Retrieve forest rights
    """
    supabase = get_supabase_client()
    
    try:
        # Build query
        query = supabase.table("forest_rights").select("*")
        
        # Filter by status if provided
        if status:
            query = query.eq("status", status)
            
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
            detail=f"Error retrieving forest rights: {str(e)}"
        )

@router.get("/my", response_model=List[ForestRight])
async def read_my_forest_rights(
    skip: int = 0,
    limit: int = 100,
    status: Optional[ForestRightStatus] = None,
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    Retrieve current user's forest rights
    """
    supabase = get_supabase_client()
    
    try:
        # Build query for current user's forest rights
        query = supabase.table("forest_rights").select("*").eq("applicant_id", str(current_user.id))
        
        # Filter by status if provided
        if status:
            query = query.eq("status", status)
            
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
            detail=f"Error retrieving forest rights: {str(e)}"
        )

@router.get("/{forest_right_id}", response_model=ForestRight)
async def read_forest_right(
    forest_right_id: UUID,
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    Get specific forest right by ID
    """
    supabase = get_supabase_client()
    
    try:
        response = supabase.table("forest_rights").select("*").eq("id", str(forest_right_id)).execute()
        
        if not response.data or len(response.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Forest right not found"
            )
            
        return response.data[0]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error retrieving forest right: {str(e)}"
        )

@router.put("/{forest_right_id}", response_model=ForestRight)
async def update_forest_right(
    forest_right_id: UUID,
    forest_right_in: ForestRightUpdate,
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    Update a forest right
    """
    supabase = get_supabase_client()
    
    try:
        # Check if forest right exists and belongs to current user
        check_response = supabase.table("forest_rights").select("*").eq("id", str(forest_right_id)).execute()
        
        if not check_response.data or len(check_response.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Forest right not found"
            )
            
        forest_right = check_response.data[0]
        
        # Only allow updates if user is the applicant or an admin
        if str(forest_right["applicant_id"]) != str(current_user.id) and not current_user.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        # Update forest right
        data = {k: v for k, v in forest_right_in.dict(exclude_unset=True).items() if v is not None}
        
        # Convert location to dict if present
        if "location" in data and data["location"]:
            data["location"] = data["location"].dict()
            
        response = supabase.table("forest_rights").update(data).eq("id", str(forest_right_id)).execute()
        
        if not response.data or len(response.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to update forest right"
            )
            
        return response.data[0]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error updating forest right: {str(e)}"
        )