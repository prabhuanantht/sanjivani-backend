from fastapi import APIRouter, Depends, HTTPException, status
from typing import Any, List, Optional
from uuid import UUID

from app.api.deps import get_current_active_user, get_current_active_admin
from app.db.database import get_supabase_client
from app.models.schemas import Feedback, FeedbackCreate, User

router = APIRouter()

@router.post("/", response_model=Feedback)
async def create_feedback(
    feedback_in: FeedbackCreate,
    current_user: Optional[User] = Depends(get_current_active_user)
) -> Any:
    """
    Submit feedback (can be anonymous or authenticated)
    """
    supabase = get_supabase_client()
    
    try:
        data = feedback_in.dict()
        
        # Set user_id if authenticated
        if current_user:
            data["user_id"] = str(current_user.id)
        
        response = supabase.table("feedback").insert(data).execute()
        
        if not response.data or len(response.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to submit feedback"
            )
        
        return response.data[0]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error submitting feedback: {str(e)}"
        )

@router.get("/", response_model=List[Feedback])
async def read_all_feedback(
    skip: int = 0,
    limit: int = 100,
    is_resolved: Optional[bool] = None,
    current_user: User = Depends(get_current_active_admin)
) -> Any:
    """
    Get all feedback (admin only)
    """
    supabase = get_supabase_client()
    
    try:
        # Build query
        query = supabase.table("feedback").select("*")
        
        # Filter by resolved status if provided
        if is_resolved is not None:
            query = query.eq("is_resolved", is_resolved)
            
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
            detail=f"Error retrieving feedback: {str(e)}"
        )

@router.get("/my", response_model=List[Feedback])
async def read_my_feedback(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    Get current user's feedback
    """
    supabase = get_supabase_client()
    
    try:
        # Build query for current user's feedback
        query = supabase.table("feedback").select("*").eq("user_id", str(current_user.id))
        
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
            detail=f"Error retrieving feedback: {str(e)}"
        )

@router.put("/{feedback_id}/resolve", response_model=Feedback)
async def resolve_feedback(
    feedback_id: UUID,
    current_user: User = Depends(get_current_active_admin)
) -> Any:
    """
    Mark feedback as resolved (admin only)
    """
    supabase = get_supabase_client()
    
    try:
        # Check if feedback exists
        check_response = supabase.table("feedback").select("*").eq("id", str(feedback_id)).execute()
        
        if not check_response.data or len(check_response.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Feedback not found"
            )
        
        # Update feedback to resolved
        data = {
            "is_resolved": True,
            "resolved_at": "now()"  # Use Supabase's now() function
        }
        
        response = supabase.table("feedback").update(data).eq("id", str(feedback_id)).execute()
        
        if not response.data or len(response.data) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to resolve feedback"
            )
            
        return response.data[0]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error resolving feedback: {str(e)}"
        )