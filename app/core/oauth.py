from typing import Dict, Any, Optional
import json
from google.oauth2 import id_token
from google.auth.transport import requests
from google_auth_oauthlib.flow import Flow
import httpx
from app.core.config import settings

# Create a Flow instance for Google OAuth
def create_google_oauth_flow(redirect_uri: str) -> Flow:
    """
    Create a Google OAuth flow instance
    """
    client_config = {
        "web": {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [redirect_uri]
        }
    }
    
    flow = Flow.from_client_config(
        client_config,
        scopes=["openid", "https://www.googleapis.com/auth/userinfo.email", "https://www.googleapis.com/auth/userinfo.profile"],
        redirect_uri=redirect_uri
    )
    
    return flow

def get_google_auth_url(redirect_uri: str) -> str:
    """
    Generate Google OAuth authorization URL
    """
    flow = create_google_oauth_flow(redirect_uri)
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="select_account"
    )
    
    return auth_url

async def exchange_code_for_token(code: str, redirect_uri: str) -> Dict[str, Any]:
    """
    Exchange authorization code for tokens
    """
    flow = create_google_oauth_flow(redirect_uri)
    flow.fetch_token(code=code)
    
    credentials = flow.credentials
    return {
        "access_token": credentials.token,
        "refresh_token": credentials.refresh_token,
        "id_token": credentials.id_token,
        "token_type": "Bearer",
        "expires_at": credentials.expiry.timestamp() if credentials.expiry else None
    }

async def get_google_user_info(token: str) -> Dict[str, Any]:
    """
    Get user information from Google using the access token
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(
            "https://www.googleapis.com/oauth2/v3/userinfo",
            headers={"Authorization": f"Bearer {token}"}
        )
        response.raise_for_status()
        return response.json()

def verify_google_id_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Verify the Google ID token and extract user information
    """
    try:
        idinfo = id_token.verify_oauth2_token(
            token, 
            requests.Request(), 
            settings.GOOGLE_CLIENT_ID
        )
        
        # Verify the token's audience matches our client ID
        if idinfo['aud'] not in [settings.GOOGLE_CLIENT_ID]:
            return None
            
        return idinfo
    except Exception:
        return None