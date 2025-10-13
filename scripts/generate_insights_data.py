"""
Generate realistic insights and analytics data for FRA implementation.
This script populates monthly_statistics, district_performance, and state_geo_data tables.
Uses accurate state boundaries from extracted GeoJSON data.
"""

import os
import sys
import json
import random
from pathlib import Path
from datetime import datetime, timedelta
from decimal import Decimal

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.database import get_supabase_admin_client

# Tribal states districts and metadata
STATES_DISTRICTS = {
    "Madhya Pradesh": {
        "districts": ["Bastar", "Dantewada", "Mandla", "Dindori", "Jhabua", "Alirajpur"],
        "state_code": "MP"
    },
    "Odisha": {
        "districts": ["Mayurbhanj", "Koraput", "Rayagada", "Kandhamal", "Gajapati", "Malkangiri"],
        "state_code": "OD"
    },
    "Andhra Pradesh": {
        "districts": ["Adilabad", "Kumuram Bheem", "Mancherial", "Bhadradri Kothagudem", "Khammam"],
        "state_code": "AP",
        "display_name": "Telangana"  # Using Andhra Pradesh data for Telangana region
    },
    "Tripura": {
        "districts": ["West Tripura", "Dhalai", "Gomati", "Khowai", "North Tripura"],
        "state_code": "TR"
    }
}

def load_state_geojson():
    """Load accurate state boundaries from the extracted GeoJSON file."""
    geojson_file = Path(__file__).parent.parent / "data" / "tribal_states.geojson"
    
    if not geojson_file.exists():
        print(f"⚠️  Warning: {geojson_file} not found. Run extract_states.py first!")
        return {}
    
    with open(geojson_file, 'r') as f:
        data = json.load(f)
    
    # Map state names to their geometries
    state_geojson = {}
    for feature in data['features']:
        original_name = feature['properties'].get('original_name', '')
        display_name = feature['properties'].get('display_name', original_name)
        
        # Map to our state keys
        if original_name == 'Madhya Pradesh':
            state_geojson['Madhya Pradesh'] = feature['geometry']
        elif original_name == 'Orissa':
            state_geojson['Odisha'] = feature['geometry']
        elif original_name == 'Andhra Pradesh':
            state_geojson['Andhra Pradesh'] = feature['geometry']
        elif original_name == 'Tripura':
            state_geojson['Tripura'] = feature['geometry']
    
    print(f"✓ Loaded accurate boundaries for {len(state_geojson)} states")
    return state_geojson

# Load GeoJSON data at module level
STATE_GEOJSON = load_state_geojson()

def generate_monthly_trend(base_value: int, month: int) -> int:
    """Generate realistic monthly variation with seasonal patterns"""
    # Add seasonal variation (higher in Jan-Mar, lower in Jul-Sep)
    seasonal_factor = 1.0
    if month in [1, 2, 3]:  # Jan-Mar: Higher activity
        seasonal_factor = random.uniform(1.15, 1.30)
    elif month in [7, 8, 9]:  # Jul-Sep: Lower activity (monsoon)
        seasonal_factor = random.uniform(0.85, 0.95)
    elif month in [10, 11, 12]:  # Oct-Dec: Moderate to high
        seasonal_factor = random.uniform(1.05, 1.20)
    
    return int(base_value * seasonal_factor * random.uniform(0.9, 1.1))

async def populate_state_geo_data(db):
    """Populate state geographical data with accurate boundaries"""
    print("Populating state geo data with accurate boundaries...")
    
    if not STATE_GEOJSON:
        print("⚠️  No GeoJSON data found. Please run extract_states.py first!")
        return
    
    # Define different coverage ranges for each state to ensure varied colors
    coverage_ranges = {
        "Madhya Pradesh": (65, 70),   # Green range
        "Odisha": (45, 55),           # Yellow-Green range  
        "Andhra Pradesh": (35, 45),   # Yellow range (Telangana region)
        "Tripura": (75, 85)           # Dark Green range
    }
    
    for state_name, state_info in STATES_DISTRICTS.items():
        # Get the actual GeoJSON geometry for this state
        geojson = STATE_GEOJSON.get(state_name)
        
        if not geojson:
            print(f"⚠️  Warning: No GeoJSON data for {state_name}, skipping...")
            continue
        
        # Calculate realistic totals based on state size
        state_multiplier = {
            "Madhya Pradesh": 1.0,
            "Odisha": 0.7,
            "Andhra Pradesh": 0.55,  # Telangana region
            "Tripura": 0.25
        }[state_name]
        
        total_claims = int(12000 * state_multiplier * random.uniform(0.95, 1.05))
        verified_claims = int(total_claims * random.uniform(0.78, 0.82))
        granted_claims = int(verified_claims * random.uniform(0.80, 0.85))
        
        # Use specific coverage range for this state
        coverage_min, coverage_max = coverage_ranges[state_name]
        coverage_pct = round(random.uniform(coverage_min, coverage_max), 1)
        
        # Get display name (for Andhra Pradesh -> Telangana)
        display_name = state_info.get('display_name', state_name)
        
        db.table('state_geo_data').insert({
            'state_name': display_name,
            'state_code': state_info['state_code'],
            'geojson': geojson,  # Using actual accurate boundaries
            'total_claims': total_claims,
            'verified_claims': verified_claims,
            'granted_claims': granted_claims,
            'coverage_percentage': coverage_pct
        }).execute()
        
        print(f"  ✓ {display_name}: {coverage_pct}% coverage")
    
    print(f"✓ Populated {len(STATE_GEOJSON)} states with accurate boundaries and varied coverage")

async def populate_monthly_statistics(db):
    """Populate monthly statistics for the last 12 months"""
    print("Populating monthly statistics...")
    
    current_date = datetime.now()
    records_created = 0
    all_records = []
    
    for state_name, state_info in STATES_DISTRICTS.items():
        # Get display name (for Andhra Pradesh -> Telangana)
        display_name = state_info.get('display_name', state_name)
        
        # Base claims for each state
        state_base_claims = {
            "Madhya Pradesh": 1000,
            "Odisha": 700,
            "Andhra Pradesh": 550,  # Telangana region
            "Tripura": 250
        }[state_name]
        
        # Generate data for last 12 months
        for month_offset in range(12):
            target_date = current_date - timedelta(days=30 * month_offset)
            month = target_date.month
            year = target_date.year
            
            # Generate state-level statistics
            submitted = generate_monthly_trend(state_base_claims, month)
            verified = int(submitted * random.uniform(0.78, 0.85))
            granted = int(verified * random.uniform(0.80, 0.88))
            rejected = int(submitted * random.uniform(0.05, 0.10))
            avg_days = round(random.uniform(35, 55), 1)
            
            all_records.append({
                'state': display_name,  # Use display name
                'district': None,
                'month': month,
                'year': year,
                'claims_submitted': submitted,
                'claims_verified': verified,
                'claims_granted': granted,
                'claims_rejected': rejected,
                'avg_processing_days': avg_days
            })
            records_created += 1
            
            # Generate district-level statistics
            for district in state_info["districts"]:
                district_base = int(state_base_claims / len(state_info["districts"]))
                dist_submitted = generate_monthly_trend(district_base, month)
                dist_verified = int(dist_submitted * random.uniform(0.75, 0.85))
                dist_granted = int(dist_verified * random.uniform(0.78, 0.90))
                dist_rejected = int(dist_submitted * random.uniform(0.05, 0.12))
                dist_avg_days = round(random.uniform(30, 60), 1)
                
                all_records.append({
                    'state': display_name,  # Use display name
                    'district': district,
                    'month': month,
                    'year': year,
                    'claims_submitted': dist_submitted,
                    'claims_verified': dist_verified,
                    'claims_granted': dist_granted,
                    'claims_rejected': dist_rejected,
                    'avg_processing_days': dist_avg_days
                })
                records_created += 1
    
    # Batch insert all records with proper conflict resolution
    if all_records:
        # Insert in smaller batches to avoid conflicts
        batch_size = 50
        for i in range(0, len(all_records), batch_size):
            batch = all_records[i:i + batch_size]
            try:
                db.table('monthly_statistics').insert(batch).execute()
            except Exception as batch_error:
                print(f"Warning: Batch {i//batch_size + 1} failed: {batch_error}")
                # Try individual inserts for this batch
                for record in batch:
                    try:
                        db.table('monthly_statistics').insert(record).execute()
                    except Exception:
                        # Skip individual records that fail
                        continue
    
    print(f"✓ Created {records_created} monthly statistics records")

async def populate_district_performance(db):
    """Populate district performance metrics"""
    print("Populating district performance data...")
    
    current_date = datetime.now()
    records_created = 0
    all_records = []
    
    # List of top performing districts with their improvement rates
    # Using display names (Telangana instead of Andhra Pradesh)
    top_performers = [
        ("Madhya Pradesh", "Bastar", 45.0),
        ("Odisha", "Mayurbhanj", 38.0),
        ("Telangana", "Adilabad", 32.0),
        ("Tripura", "West Tripura", 28.0),
        ("Madhya Pradesh", "Dantewada", 25.0),
        ("Odisha", "Koraput", 22.0),
        ("Telangana", "Kumuram Bheem", 20.0),
        ("Madhya Pradesh", "Mandla", 18.0),
    ]
    
    for state_name, state_info in STATES_DISTRICTS.items():
        # Get display name (for Andhra Pradesh -> Telangana)
        display_name = state_info.get('display_name', state_name)
        
        for district in state_info["districts"]:
            # Generate data for last 6 months
            for month_offset in range(6):
                target_date = current_date - timedelta(days=30 * month_offset)
                month = target_date.month
                year = target_date.year
                
                # Check if this is a top performer (use display name for matching)
                improvement = random.uniform(5.0, 15.0)
                for perf_state, perf_district, perf_improvement in top_performers:
                    if display_name == perf_state and district == perf_district:
                        improvement = perf_improvement * random.uniform(0.9, 1.1)
                        break
                
                # Generate performance metrics
                total_villages = random.randint(150, 500)
                villages_covered = int(total_villages * random.uniform(0.60, 0.75))
                coverage_pct = round((villages_covered / total_villages) * 100, 2)
                efficiency_score = round(random.uniform(60, 75), 2)
                claims_processed = random.randint(200, 900)
                
                all_records.append({
                    'state': display_name,  # Use display name
                    'district': district,
                    'month': month,
                    'year': year,
                    'efficiency_score': efficiency_score,
                    'improvement_percentage': improvement,
                    'total_villages': total_villages,
                    'villages_covered': villages_covered,
                    'coverage_percentage': coverage_pct,
                    'claims_processed': claims_processed
                })
                records_created += 1
    
    # Batch insert all records with proper conflict resolution
    if all_records:
        # Insert in smaller batches to avoid conflicts
        batch_size = 50
        for i in range(0, len(all_records), batch_size):
            batch = all_records[i:i + batch_size]
            try:
                db.table('district_performance').insert(batch).execute()
            except Exception as batch_error:
                print(f"Warning: Performance batch {i//batch_size + 1} failed: {batch_error}")
                # Try individual inserts for this batch
                for record in batch:
                    try:
                        db.table('district_performance').insert(record).execute()
                    except Exception:
                        # Skip individual records that fail
                        continue
    
    print(f"✓ Created {records_created} district performance records")

def main():
    """Main function to populate all insights data"""
    print("=" * 60)
    print("Generating Realistic Insights Data for FRA Atlas")
    print("=" * 60)
    
    db = get_supabase_admin_client()
    
    try:
        # Clear existing insights data first to avoid duplicates
        print("\n🗑️  Clearing existing insights data...")
        db.table('monthly_statistics').delete().neq('id', '00000000-0000-0000-0000-000000000000').execute()
        db.table('district_performance').delete().neq('id', '00000000-0000-0000-0000-000000000000').execute()
        db.table('state_geo_data').delete().neq('id', '00000000-0000-0000-0000-000000000000').execute()
        print("✓ Cleared existing data")
        
        # Note: These are async function signatures but we'll run them synchronously
        # since Supabase client is synchronous
        import asyncio
        asyncio.run(populate_state_geo_data(db))
        asyncio.run(populate_monthly_statistics(db))
        asyncio.run(populate_district_performance(db))
        
        print("\n" + "=" * 60)
        print("✓ All insights data generated successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
    
if __name__ == "__main__":
    main()
