from fastapi import APIRouter

from app.api.endpoints import auth, users, fra_atlas, schemes, resources, feedback, llm, decision_support, patta, insights

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(fra_atlas.router, prefix="/fra", tags=["fra_atlas"])
api_router.include_router(schemes.router, prefix="/schemes", tags=["schemes"])
api_router.include_router(resources.router, prefix="/resources", tags=["resources"])
api_router.include_router(feedback.router, prefix="/feedback", tags=["feedback"])
api_router.include_router(llm.router, prefix="/llm", tags=["llm"])
api_router.include_router(decision_support.router, prefix="/decision-support", tags=["decision_support"])
api_router.include_router(patta.router, prefix="/patta", tags=["patta_processing"])
api_router.include_router(insights.router, prefix="/insights", tags=["insights"])