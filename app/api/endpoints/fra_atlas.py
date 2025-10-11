from fastapi import APIRouter, Query, HTTPException
from typing import Optional, Dict, Any, List
import logging
from datetime import datetime

from app.db.database import get_supabase_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/claims")
async def get_fra_claims(
    state: Optional[str] = Query(None, description="Filter by state"),
    district: Optional[str] = Query(None, description="Filter by district"),
    claim_type: Optional[str] = Query(None, description="Filter by claim type (land_type)"),
    status: Optional[str] = Query(None, description="Filter by status"),
    bounds: Optional[str] = Query(None, description="Geographical bounds as 'min_lat,min_lng,max_lat,max_lng'"),
    limit: Optional[int] = Query(1000, description="Maximum number of records to return")
):
    """
    Get FRA claims data in GeoJSON format for the Atlas map.
    Maps Patta records to FRA claim format.
    """
    try:
        client = get_supabase_client()
        
        # Build query
        query = client.table('patta_records').select(
            'id, document_number, survey_number, village_name, district, state, '
            'land_type, total_area_hectares, total_area_acres, '
            'owner_name, tenure_type, status, validation_status, coordinates, '
            'created_at, updated_at'
        )
        
        # Apply filters
        if state and state != 'all':
            # Map state abbreviations to full names
            state_mapping = {
                'mp': 'Madhya Pradesh',
                'tripura': 'Tripura', 
                'odisha': 'Odisha',
                'telangana': 'Telangana'
            }
            full_state_name = state_mapping.get(state.lower(), state)
            query = query.eq('state', full_state_name)
            
        if district and district != 'all':
            query = query.eq('district', district)
            
        if claim_type and claim_type != 'all':
            # Map claim types
            claim_type_mapping = {
                'ifr': 'agricultural',  # Individual Forest Rights -> Agricultural
                'cfr': 'forest',        # Community Forest Rights -> Forest
                'cr': 'other'           # Community Rights -> Other
            }
            land_type = claim_type_mapping.get(claim_type.lower(), claim_type)
            query = query.eq('land_type', land_type)
            
        if status and status != 'all':
            # Map status values
            status_mapping = {
                'pending': 'pending',
                'approved': 'approved', 
                'rejected': 'rejected',
                'granted': 'approved'  # Map granted to approved
            }
            mapped_status = status_mapping.get(status.lower(), status)
            query = query.eq('status', mapped_status)
        
        # Apply geographical bounds filter if provided
        if bounds:
            try:
                min_lat, min_lng, max_lat, max_lng = map(float, bounds.split(','))
                # Filter by bounds using coordinates data
                query = query.filter('coordinates->bounds->>min_lat', 'gte', str(min_lat))
                query = query.filter('coordinates->bounds->>max_lat', 'lte', str(max_lat))
                query = query.filter('coordinates->bounds->>min_lng', 'gte', str(min_lng))
                query = query.filter('coordinates->bounds->>max_lng', 'lte', str(max_lng))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid bounds format")
        
        # Only get records with coordinates
        query = query.not_.is_('coordinates', 'null')
        query = query.limit(limit)
        
        result = query.execute()
        
        if not result.data:
            return {
                "type": "FeatureCollection",
                "features": []
            }
        
        # Convert to GeoJSON format with FRA claim properties
        features = []
        
        for record in result.data:
            coordinates_data = record.get('coordinates')
            if not coordinates_data:
                continue
                
            # Map land_type to claim_type for frontend
            land_type = record.get('land_type', '').lower()
            claim_type = 'IFR'  # Default
            if land_type == 'forest':
                claim_type = 'CFR'
            elif land_type in ['other', 'residential']:
                claim_type = 'CR'
            
            # Map status
            status = record.get('status', 'pending')
            mapped_status = 'Pending'
            if status == 'approved':
                mapped_status = 'Approved'
            elif status == 'rejected':
                mapped_status = 'Rejected'
            elif status == 'validated':
                mapped_status = 'Approved'
            
            properties = {
                "id": record["id"],
                "claimType": claim_type,
                "status": mapped_status,
                "area": record.get("total_area_hectares", 0),
                "village": record.get("village_name", ""),
                "district": record.get("district", ""),
                "state": record.get("state", ""),
                "owner": record.get("owner_name", ""),
                "document_number": record.get("document_number", ""),
                "survey_number": record.get("survey_number", ""),
                "tenure_type": record.get("tenure_type", ""),
                "land_type": record.get("land_type", "")
            }
            
            # Use polygon geometry if available, otherwise create point from center
            geometry = None
            
            if coordinates_data.get("polygon"):
                geometry = coordinates_data["polygon"]
            elif coordinates_data.get("center"):
                center = coordinates_data["center"]
                geometry = {
                    "type": "Point",
                    "coordinates": [center["lng"], center["lat"]]
                }
            
            if geometry:
                features.append({
                    "type": "Feature",
                    "geometry": geometry,
                    "properties": properties
                })
        
        return {
            "type": "FeatureCollection",
            "features": features
        }
        
    except Exception as e:
        logger.error(f"Error fetching FRA claims: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch FRA claims data")

@router.get("/overview")
async def get_fra_overview(
    state: Optional[str] = Query(None, description="Filter by state"),
    district: Optional[str] = Query(None, description="Filter by district")
):
    """
    Get overview statistics for FRA Atlas dashboard.
    """
    try:
        client = get_supabase_client()
        
        # Build base query
        query = client.table('patta_records').select('*')
        
        if state and state != 'all':
            state_mapping = {
                'mp': 'Madhya Pradesh',
                'tripura': 'Tripura', 
                'odisha': 'Odisha',
                'telangana': 'Telangana'
            }
            full_state_name = state_mapping.get(state.lower(), state)
            query = query.eq('state', full_state_name)
            
        if district and district != 'all':
            query = query.eq('district', district)
        
        result = query.execute()
        records = result.data
        
        if not records:
            return {
                "totalClaims": "0",
                "approved": "0", 
                "pending": "0",
                "rejected": "0",
                "coverageArea": "0 hectares",
                "villages": "0"
            }
        
        # Calculate statistics
        total_claims = len(records)
        approved = len([r for r in records if r.get('status') in ['approved', 'validated']])
        pending = len([r for r in records if r.get('status') in ['pending', 'processing']])
        rejected = len([r for r in records if r.get('status') == 'rejected'])
        
        total_area = sum([float(r.get('total_area_hectares', 0)) for r in records])
        villages = len(set([r.get('village_name') for r in records if r.get('village_name')]))
        
        # Format numbers with commas
        def format_number(num):
            if num >= 1000000:
                return f"{num/1000000:.1f}M"
            elif num >= 1000:
                return f"{num/1000:.1f}K"
            else:
                return str(num)
        
        return {
            "totalClaims": format_number(total_claims),
            "approved": format_number(approved),
            "pending": format_number(pending), 
            "rejected": format_number(rejected),
            "coverageArea": f"{total_area/1000:.1f}K hectares" if total_area >= 1000 else f"{total_area:.0f} hectares",
            "villages": f"{villages}+"
        }
        
    except Exception as e:
        logger.error(f"Error fetching FRA overview: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch overview data")

@router.get("/districts")
async def get_districts_by_state(
    state: str = Query(..., description="State to get districts for")
):
    """
    Get districts for a specific state.
    """
    try:
        client = get_supabase_client()
        
        # Map state abbreviations to full names
        state_mapping = {
            'mp': 'Madhya Pradesh',
            'tripura': 'Tripura', 
            'odisha': 'Odisha',
            'telangana': 'Telangana'
        }
        full_state_name = state_mapping.get(state.lower(), state)
        
        query = client.table('patta_records').select('district').eq('state', full_state_name)
        result = query.execute()
        
        districts = list(set([r['district'] for r in result.data if r.get('district')]))
        districts.sort()
        
        return {
            "districts": [{"value": d.lower().replace(' ', '_'), "label": d} for d in districts]
        }
        
    except Exception as e:
        logger.error(f"Error fetching districts: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch districts")

@router.get("/table-data")
async def get_table_data(
    state: Optional[str] = Query(None, description="Filter by state"),
    limit: Optional[int] = Query(50, description="Number of records to return")
):
    """
    Get tabular data for FRA Atlas data table.
    """
    try:
        client = get_supabase_client()
        
        # Get aggregated data by district
        query = client.table('patta_records').select('*')
        
        if state and state != 'all':
            state_mapping = {
                'mp': 'Madhya Pradesh',
                'tripura': 'Tripura', 
                'odisha': 'Odisha',
                'telangana': 'Telangana'
            }
            full_state_name = state_mapping.get(state.lower(), state)
            query = query.eq('state', full_state_name)
        
        result = query.execute()
        records = result.data
        
        # Group by district and calculate statistics
        district_stats = {}
        
        for record in records:
            district = record.get('district', 'Unknown')
            state_name = record.get('state', 'Unknown')
            land_type = record.get('land_type', '').lower()
            status = record.get('status', '')
            
            if district not in district_stats:
                district_stats[district] = {
                    'district': district,
                    'state': state_name,
                    'ifr': 0,  # Individual Forest Rights (agricultural)
                    'cfr': 0,  # Community Forest Rights (forest)
                    'cr': 0,   # Community Rights (other)
                    'approved': 0,
                    'pending': 0
                }
            
            # Count by claim type
            if land_type == 'agricultural':
                district_stats[district]['ifr'] += 1
            elif land_type == 'forest':
                district_stats[district]['cfr'] += 1
            else:
                district_stats[district]['cr'] += 1
            
            # Count by status
            if status in ['approved', 'validated']:
                district_stats[district]['approved'] += 1
            elif status in ['pending', 'processing']:
                district_stats[district]['pending'] += 1
        
        # Convert to list and limit results
        table_data = list(district_stats.values())[:limit]
        
        return table_data
        
    except Exception as e:
        logger.error(f"Error fetching table data: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch table data")

@router.get("/villages")
async def get_village_boundaries():
    """
    Get village boundaries for map display.
    """
    try:
        client = get_supabase_client()
        
        # Get unique villages with their coordinates
        query = client.table('patta_records').select(
            'village_name, district, state, coordinates'
        ).not_.is_('coordinates', 'null')
        
        result = query.execute()
        
        # Group by village and create boundaries
        village_data = {}
        
        for record in result.data:
            village_name = record.get('village_name')
            if not village_name or village_name in village_data:
                continue
                
            coordinates = record.get('coordinates', {})
            center = coordinates.get('center', {})
            
            if center.get('lat') and center.get('lng'):
                village_data[village_name] = {
                    "type": "Feature",
                    "properties": {
                        "id": len(village_data) + 1,
                        "name": village_name,
                        "district": record.get('district', ''),
                        "state": record.get('state', ''),
                        "population": 1000 + len(village_name) * 100  # Mock population
                    },
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [[
                            [center['lng'] - 0.01, center['lat'] - 0.01],
                            [center['lng'] + 0.01, center['lat'] - 0.01],
                            [center['lng'] + 0.01, center['lat'] + 0.01],
                            [center['lng'] - 0.01, center['lat'] + 0.01],
                            [center['lng'] - 0.01, center['lat'] - 0.01]
                        ]]
                    }
                }
        
        return {
            "type": "FeatureCollection",
            "features": list(village_data.values())
        }
        
    except Exception as e:
        logger.error(f"Error fetching village boundaries: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch village boundaries")

@router.get("/forest-areas")
async def get_forest_areas():
    """
    Get forest areas for map display.
    """
    try:
        client = get_supabase_client()
        
        # Get forest type land records
        query = client.table('patta_records').select(
            'village_name, district, state, coordinates, total_area_hectares'
        ).eq('land_type', 'forest').not_.is_('coordinates', 'null')
        
        result = query.execute()
        
        # Create forest area polygons
        features = []
        processed_areas = set()
        
        for i, record in enumerate(result.data[:20]):  # Limit to 20 forest areas
            village_name = record.get('village_name')
            area_key = f"{village_name}_{record.get('district')}"
            
            if area_key in processed_areas:
                continue
            processed_areas.add(area_key)
            
            coordinates = record.get('coordinates', {})
            polygon = coordinates.get('polygon')
            
            if polygon:
                features.append({
                    "type": "Feature",
                    "properties": {
                        "id": i + 1,
                        "name": f"{village_name} Forest Area",
                        "type": "Protected Forest",
                        "area_hectares": record.get('total_area_hectares', 0)
                    },
                    "geometry": polygon
                })
        
        return {
            "type": "FeatureCollection", 
            "features": features
        }
        
    except Exception as e:
        logger.error(f"Error fetching forest areas: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch forest areas")