from fastapi import APIRouter, Depends, HTTPException, status
from typing import Any, Dict, Optional

from app.api.deps import get_current_active_user
from app.models.schemas import QueryCreate, QueryResponse, User
from app.core.config import settings
from app.services.llm_service import LLMService
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

router = APIRouter()
llm_service = LLMService()
security = HTTPBearer(auto_error=False)

async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[User]:
    """
    Get current user if token is provided, otherwise return None
    """
    if not credentials or not credentials.credentials:
        return None
    
    try:
        # Import here to avoid circular imports
        from app.core.auth import get_current_user
        user = await get_current_user(credentials.credentials)
        if not user:
            return None
            
        return User(
            id=user.id,
            email=user.email,
            full_name=user.user_metadata.get("full_name", ""),
            is_active=user.user_metadata.get("is_active", True),
            is_admin=user.user_metadata.get("is_admin", False),
            created_at=user.created_at,
            updated_at=user.updated_at
        )
    except Exception:
        return None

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

@router.post("/chat", response_model=Dict[str, Any])
async def chat_query(
    query_in: QueryCreate,
    current_user: Optional[User] = Depends(get_current_user_optional)
) -> Any:
    """
    Process a chatbot query with comprehensive application context from README_CHATBOT.md
    """
    if not settings.GEMINI_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Gemini API not configured"
        )
    
    try:
        # Get user ID if authenticated
        user_id = current_user.id if current_user else None
        
        # Read the comprehensive chatbot documentation
        import os
        # Correct path: README_CHATBOT.md is in the backend root directory
        readme_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), 'README_CHATBOT.md')
        
        try:
            with open(readme_path, 'r', encoding='utf-8') as f:
                full_documentation = f.read()
        except FileNotFoundError:
            # Try alternative path
            try:
                readme_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'README_CHATBOT.md')
                with open(readme_path, 'r', encoding='utf-8') as f:
                    full_documentation = f.read()
            except FileNotFoundError:
                # Fallback to basic context if README not found
                full_documentation = """# Sanjivani Chatbot & Website User Guide
Welcome to the Sanjivani platform! This guide helps you understand and navigate every feature of the website.

## About the Project
This project is part of SIH 2025 Problem Statement 25108: Development of AI-powered FRA Atlas and WebGIS-based Decision Support System.

## Key Features
- FRA Atlas with interactive maps
- Insights Dashboard
- Digitization & AI capabilities
- Decision Support System
- Government schemes information
- Resources and help documentation
- AI-powered chatbot assistance"""
        
        # Create comprehensive chat context with full documentation
        chat_context = {
            "type": "chatbot",
            "application": "Sanjivani",
            "knowledge_base": full_documentation,
            "context_type": "rag_documentation",
            "capabilities": [
                "Forest Rights Act (FRA) information",
                "Government schemes and benefits",
                "Tribal community resources",
                "Decision support guidance",
                "Navigation assistance",
                "Project background and objectives",
                "Team information",
                "Contact details and resources"
            ],
            **(query_in.context or {})
        }
        
        # Process query using LLM service with comprehensive context
        response = await llm_service.process_chatbot_query(
            query_text=query_in.query_text,
            user_id=user_id,
            context=chat_context
        )
        
        if not response.get("success", False):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=response.get("error", "Unknown error processing chat query")
            )
        
        return {
            "message": response.get("text"),
            "success": True,
            "suggestions": response.get("suggestions", [])
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing chat query: {str(e)}"
        )