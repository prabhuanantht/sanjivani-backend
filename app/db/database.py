from supabase import create_client, Client
from app.core.config import settings

# Initialize Supabase client
supabase: Client = create_client(
    settings.SUPABASE_URL,
    settings.SUPABASE_KEY
)

# Initialize admin client with service role key for privileged operations
supabase_admin: Client = create_client(
    settings.SUPABASE_URL,
    settings.SUPABASE_SERVICE_KEY
)

def get_supabase_client() -> Client:
    """
    Returns the Supabase client instance
    """
    return supabase

def get_supabase_admin_client() -> Client:
    """
    Returns the Supabase admin client instance with service role privileges
    """
    return supabase_admin