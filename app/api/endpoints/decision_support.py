from fastapi import APIRouter, Depends, HTTPException, status
from typing import Any, Dict, List, Optional
from uuid import UUID

from app.api.deps import get_current_active_user, get_current_active_admin
from app.db.database import get_supabase_client
from app.models.schemas import User

router = APIRouter()

@router.get("/insights/fra")
async def get_fra_insights(
    current_user: User = Depends(get_current_active_admin)
) -> Any:
    """
    Get insights on Forest Rights Act claims (admin only)
    """
    supabase = get_supabase_client()
    
    try:
        # Get counts by status
        status_counts = {}
        statuses = ["pending", "approved", "rejected"]
        
        for status in statuses:
            count_response = supabase.table("forest_rights").select("id", count="exact").eq("status", status).execute()
            status_counts[status] = count_response.count if hasattr(count_response, "count") else 0
        
        # Get total area by type
        area_by_type = {}
        types = ["individual", "community"]
        
        for type_name in types:
            area_response = supabase.rpc(
                "sum_area_by_type", 
                {"type_filter": type_name}
            ).execute()
            
            area_by_type[type_name] = area_response.data[0]["sum"] if area_response.data else 0
        
        # Get recent applications
        recent_applications = supabase.table("forest_rights").select("*").order("created_at", desc=True).limit(5).execute()
        
        return {
            "status_counts": status_counts,
            "area_by_type": area_by_type,
            "recent_applications": recent_applications.data if recent_applications.data else []
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving insights: {str(e)}"
        )

@router.get("/insights/schemes")
async def get_scheme_insights(
    current_user: User = Depends(get_current_active_admin)
) -> Any:
    """
    Get insights on schemes and benefits (admin only)
    """
    supabase = get_supabase_client()
    
    try:
        # Get counts by type
        type_counts = {}
        types = ["financial", "educational", "healthcare", "livelihood", "infrastructure", "other"]
        
        for type_name in types:
            count_response = supabase.table("schemes").select("id", count="exact").eq("type", type_name).execute()
            type_counts[type_name] = count_response.count if hasattr(count_response, "count") else 0
        
        # Get active vs inactive counts
        active_count = supabase.table("schemes").select("id", count="exact").eq("is_active", True).execute()
        inactive_count = supabase.table("schemes").select("id", count="exact").eq("is_active", False).execute()
        
        # Get recent schemes
        recent_schemes = supabase.table("schemes").select("*").order("created_at", desc=True).limit(5).execute()
        
        return {
            "type_counts": type_counts,
            "status_counts": {
                "active": active_count.count if hasattr(active_count, "count") else 0,
                "inactive": inactive_count.count if hasattr(inactive_count, "count") else 0
            },
            "recent_schemes": recent_schemes.data if recent_schemes.data else []
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving insights: {str(e)}"
        )

@router.get("/insights/users")
async def get_user_insights(
    current_user: User = Depends(get_current_active_admin)
) -> Any:
    """
    Get insights on user activity (admin only)
    """
    supabase = get_supabase_client()
    
    try:
        # Get total user count
        user_count = supabase.rpc("count_users").execute()
        
        # Get active vs inactive users
        active_users = supabase.rpc("count_active_users").execute()
        inactive_users = supabase.rpc("count_inactive_users").execute()
        
        # Get recent signups
        recent_signups = supabase.rpc("get_recent_users", {"limit_count": 5}).execute()
        
        return {
            "total_users": user_count.data[0]["count"] if user_count.data else 0,
            "user_status": {
                "active": active_users.data[0]["count"] if active_users.data else 0,
                "inactive": inactive_users.data[0]["count"] if inactive_users.data else 0
            },
            "recent_signups": recent_signups.data if recent_signups.data else []
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving insights: {str(e)}"
        )

@router.get("/recommendations")
async def get_personalized_recommendations(
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    Get personalized recommendations for the current user
    """
    supabase = get_supabase_client()
    
    try:
        # Get schemes that might be relevant to the user
        relevant_schemes = supabase.rpc(
            "get_recommended_schemes", 
            {"user_id_param": str(current_user.id)}
        ).execute()
        
        # Get resources that might be relevant to the user
        relevant_resources = supabase.rpc(
            "get_recommended_resources", 
            {"user_id_param": str(current_user.id)}
        ).execute()
        
        return {
            "recommended_schemes": relevant_schemes.data if relevant_schemes.data else [],
            "recommended_resources": relevant_resources.data if relevant_resources.data else []
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving recommendations: {str(e)}"
        )