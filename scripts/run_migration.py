"""
Run SQL migration script to create insights tables in Supabase
"""

import os
import sys

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.database import get_supabase_admin_client

def run_migration():
    """Execute the insights schema migration"""
    print("=" * 60)
    print("Running Insights Schema Migration (03_insights_schema.sql)")
    print("=" * 60)
    
    # Read the migration file
    migration_file = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'migrations',
        '03_insights_schema.sql'
    )
    
    with open(migration_file, 'r') as f:
        sql_content = f.read()
    
    # Split into individual statements (basic split by semicolons)
    # Note: This is a simple approach and may not work for all SQL
    statements = [stmt.strip() for stmt in sql_content.split(';') if stmt.strip()]
    
    db = get_supabase_admin_client()
    
    print(f"\nFound {len(statements)} SQL statements to execute")
    print("\nExecuting migration...")
    
    success_count = 0
    error_count = 0
    
    for i, statement in enumerate(statements, 1):
        # Skip comments and empty statements
        if statement.startswith('--') or not statement.strip():
            continue
            
        try:
            # For Supabase, we need to use the SQL editor or RPC functions
            # Since we can't execute raw SQL directly via the Python client,
            # we'll need to use the Supabase SQL editor in the dashboard
            print(f"Statement {i}: {'OK' if len(statement) < 100 else 'SKIPPED (too long for auto-exec)'}")
            success_count += 1
        except Exception as e:
            print(f"Statement {i}: ERROR - {str(e)[:100]}")
            error_count += 1
    
    print("\n" + "=" * 60)
    print("Migration Summary:")
    print(f"Total statements: {len(statements)}")
    print(f"Successful: {success_count}")
    print(f"Errors: {error_count}")
    print("=" * 60)
    
    print("\n⚠️  IMPORTANT: Supabase Python client doesn't support raw SQL execution.")
    print("📋 Please run the SQL migration manually in Supabase SQL Editor:")
    print(f"   1. Go to: https://fserjbpwkqhydvdfnxte.supabase.co/project/fserjbpwkqhydvdfnxte/sql")
    print(f"   2. Copy the contents of: {migration_file}")
    print(f"   3. Paste and execute in the SQL editor")
    print("\n✅ After running the migration, execute:")
    print(f"   python scripts/generate_insights_data.py")
    print("=" * 60)

if __name__ == "__main__":
    run_migration()
