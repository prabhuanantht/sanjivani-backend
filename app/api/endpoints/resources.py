from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import Any, List, Optional
from uuid import UUID

from app.api.deps import get_current_active_user, get_current_active_admin
from app.db.database import get_supabase_client
from app.models.schemas import Resource, ResourceCreate, ResourceUpdate, User, ResourceType

router = APIRouter()

@router.post("/", response_model=Resource)
async def create_resource(
    resource_in: ResourceCreate,
    current_user: User = Depends(get_current_active_admin)
) -> Any:
    """
    Create new resource (admin only)
    """
    supabase = get_supabase_client()
    
    try:
        data = resource_in.dict()
        response = supabase.table("resources").insert(data).execute()
        
        if not response.data or len(response.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create resource"
            )
        
        return response.data[0]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error creating resource: {str(e)}"
        )

@router.get("/", response_model=List[Resource])
async def read_resources(
    skip: int = 0,
    limit: int = 100,
    type: Optional[ResourceType] = None,
    language: Optional[str] = None,
    tag: Optional[str] = None,
    is_featured: Optional[bool] = None
) -> Any:
    """
    Retrieve resources with optional filtering (public endpoint)
    """
    supabase = get_supabase_client()
    
    try:
        # Build query
        query = supabase.table("resources").select("*")
        
        # Apply filters
        if type:
            query = query.eq("type", type)
        if language:
            query = query.eq("language", language)
        if is_featured is not None:
            query = query.eq("is_featured", is_featured)
        if tag:
            # Filter by tag (requires contains operator for array)
            query = query.contains("tags", [tag])
            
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
            detail=f"Error retrieving resources: {str(e)}"
        )

@router.get("/{resource_id}", response_model=Resource)
async def read_resource(
    resource_id: UUID
) -> Any:
    """
    Get specific resource by ID (public endpoint)
    """
    supabase = get_supabase_client()
    
    try:
        response = supabase.table("resources").select("*").eq("id", str(resource_id)).execute()
        
        if not response.data or len(response.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resource not found"
            )
            
        return response.data[0]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error retrieving resource: {str(e)}"
        )

@router.put("/{resource_id}", response_model=Resource)
async def update_resource(
    resource_id: UUID,
    resource_in: ResourceUpdate,
    current_user: User = Depends(get_current_active_admin)
) -> Any:
    """
    Update a resource (admin only)
    """
    supabase = get_supabase_client()
    
    try:
        # Check if resource exists
        check_response = supabase.table("resources").select("*").eq("id", str(resource_id)).execute()
        
        if not check_response.data or len(check_response.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resource not found"
            )
        
        # Update resource
        data = {k: v for k, v in resource_in.dict(exclude_unset=True).items() if v is not None}
        response = supabase.table("resources").update(data).eq("id", str(resource_id)).execute()
        
        if not response.data or len(response.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to update resource"
            )
            
        return response.data[0]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error updating resource: {str(e)}"
        )