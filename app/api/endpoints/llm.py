from fastapi import APIRouter, Depends, HTTPException, status
from typing import Any, Dict, Optional

from app.api.deps import get_current_active_user
from app.models.schemas import QueryCreate, QueryResponse, User
from app.core.config import settings
from app.services.llm_service import LLMService

router = APIRouter()
llm_service = LLMService()

@router.post("/query", response_model=QueryResponse)
async def process_llm_query(
    query_in: QueryCreate,
    current_user: Optional[User] = Depends(get_current_active_user)
) -> Any:
    """
    Process a query using Gemini LLM
    """
    if not settings.GEMINI_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Gemini API not configured"
        )
    
    try:
        # Get user ID if authenticated
        user_id = current_user.id if current_user else None
        
        # Process query using LLM service
        response = await llm_service.process_query(
            query_text=query_in.query_text,
            user_id=user_id,
            context=query_in.context
        )
        
        if not response.get("success", False):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=response.get("error", "Unknown error processing query")
            )
        
        return response
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing query: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing query: {str(e)}"
        )