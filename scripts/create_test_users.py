#!/usr/bin/env python3
"""
Script to create test user accounts for government officials
"""

import asyncio
from datetime import datetime
import sys
import os

# Add the app directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from app.db.database import get_supabase_admin_client

# Test user accounts for different government roles
TEST_USERS = [
    {
        "email": "central.admin@gov.in",
        "password": "CentralAdmin@2025",
        "full_name": "Central Ministry Officer",
        "is_admin": True,
        "is_active": True,
        "role": "central_admin",
        "department": "Ministry of Tribal Affairs"
    },
    {
        "email": "mp.officer@gov.in", 
        "password": "MPOfficer@2025",
        "full_name": "Madhya Pradesh State Officer",
        "is_admin": False,
        "is_active": True,
        "role": "state_officer",
        "department": "MP Tribal Welfare Department"
    },
    {
        "email": "bastar.district@gov.in",
        "password": "DistrictOfficer@2025", 
        "full_name": "Bastar District Collector",
        "is_admin": False,
        "is_active": True,
        "role": "district_officer",
        "department": "Bastar District Administration"
    },
    {
        "email": "block.officer@gov.in",
        "password": "BlockOfficer@2025",
        "full_name": "Block Development Officer",
        "is_admin": False,
        "is_active": True,
        "role": "block_officer", 
        "department": "Block Administration"
    },
    {
        "email": "field.worker@gov.in",
        "password": "FieldWorker@2025",
        "full_name": "Field Verification Officer",
        "is_admin": False,
        "is_active": True,
        "role": "field_worker",
        "department": "Field Operations"
    }
]

async def create_test_users():
    """Create test user accounts"""
    print("Creating test user accounts...")
    
    client = get_supabase_admin_client()
    
    for user_data in TEST_USERS:
        try:
            # Create user with Supabase Auth
            response = client.auth.admin.create_user({
                "email": user_data["email"],
                "password": user_data["password"],
                "email_confirm": True,  # Auto-confirm email
                "user_metadata": {
                    "full_name": user_data["full_name"],
                    "is_admin": user_data["is_admin"],
                    "is_active": user_data["is_active"],
                    "role": user_data["role"],
                    "department": user_data["department"]
                }
            })
            
            if response.user:
                print(f"✅ Created user: {user_data['email']} ({user_data['role']})")
            else:
                print(f"❌ Failed to create user: {user_data['email']}")
                
        except Exception as e:
            print(f"❌ Error creating user {user_data['email']}: {str(e)}")
    
    print("\n🎉 Test user creation completed!")
    print("\n📋 Test Login Credentials:")
    print("=" * 50)
    for user_data in TEST_USERS:
        print(f"Role: {user_data['role'].replace('_', ' ').title()}")
        print(f"Email: {user_data['email']}")
        print(f"Password: {user_data['password']}")
        print(f"Department: {user_data['department']}")
        print("-" * 30)

if __name__ == "__main__":
    asyncio.run(create_test_users())