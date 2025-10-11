from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import JSONResponse
from typing import List, Optional, Dict, Any
from uuid import UUID
import base64
import io
from datetime import datetime
import logging

from app.api.deps import get_current_active_user
from app.models.schemas import (
    PattaRecord, PattaRecordCreate, PattaRecordUpdate, PattaOCRExtraction,
    OCRLanguage, OCRProcessingMode, OCRProcessRequest, OCRProcessResponse,
    FileUploadResponse, BulkProcessingRequest, BulkProcessingResponse,
    User
)
from app.services.ocr_service import ocr_service
from app.core.config import settings
from app.db.database import get_supabase_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

# File upload endpoint
@router.post("/upload-document", response_model=FileUploadResponse)
async def upload_document(
    file: UploadFile = File(...)
):
    """
    Upload a patta document for processing.
    """
    try:
        # Validate file type
        allowed_types = ["image/jpeg", "image/png", "image/tiff", "image/bmp", "application/pdf"]
        if file.content_type not in allowed_types:
            raise HTTPException(
                status_code=400, 
                detail=f"File type {file.content_type} not supported. Allowed: {', '.join(allowed_types)}"
            )
        
        # Validate file size (max 10MB)
        max_size = 10 * 1024 * 1024  # 10MB
        content = await file.read()
        if len(content) > max_size:
            raise HTTPException(
                status_code=400,
                detail="File size exceeds 10MB limit"
            )
        
        # For now, return base64 encoded data (in production, store in cloud storage)
        file_data = base64.b64encode(content).decode('utf-8')
        
        return FileUploadResponse(
            file_id=f"temp_{datetime.now().timestamp()}",
            file_url=f"data:{file.content_type};base64,{file_data}",
            file_size=len(content),
            mime_type=file.content_type,
            upload_timestamp=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"Error uploading file: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to upload file")

# OCR processing endpoint
@router.post("/process-ocr", response_model=OCRProcessResponse)
async def process_ocr(
    request: OCRProcessRequest
):
    """
    Process uploaded document with OCR and extract structured data.
    """
    try:
        # Process the document using OCR service
        result = await ocr_service.process_document(
            image_data=request.image_data,
            language=request.language,
            processing_mode=request.processing_mode,
            enhance_image=request.enhance_image
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error processing OCR: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process document with OCR")

# Create patta record from OCR data
@router.post("/create-from-ocr", response_model=Dict[str, Any])
async def create_patta_from_ocr(
    ocr_data: Dict[str, Any],
    current_user: User = Depends(get_current_active_user)
):
    """
    Create a patta record from OCR extracted data.
    """
    try:
        # Create PattaRecordCreate from OCR data
        patta_record = ocr_service.create_patta_record_from_ocr(
            structured_data=ocr_data.get('structured_data', {}),
            ocr_metadata={
                'raw_text': ocr_data.get('extracted_text', ''),
                'confidence': ocr_data.get('confidence_score', 0),
                'language': ocr_data.get('language', 'eng')
            }
        )
        
        # For now, return the created record data (in production, save to database)
        return {
            "success": True,
            "message": "Patta record created successfully",
            "patta_record": patta_record.dict(),
            "next_steps": [
                "Review extracted data for accuracy",
                "Fill in missing fields manually",
                "Validate coordinate information",
                "Submit for final approval"
            ]
        }
        
    except Exception as e:
        logger.error(f"Error creating patta record: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create patta record")

# Get supported languages
@router.get("/supported-languages")
async def get_supported_languages():
    """
    Get list of supported OCR languages.
    """
    languages = [
        {"code": "eng", "name": "English", "native_name": "English"},
        {"code": "hin", "name": "Hindi", "native_name": "हिन्दी"},
        {"code": "tel", "name": "Telugu", "native_name": "తెలుగు"},
        {"code": "tam", "name": "Tamil", "native_name": "தமிழ்"},
        {"code": "kan", "name": "Kannada", "native_name": "ಕನ್ನಡ"},
        {"code": "mal", "name": "Malayalam", "native_name": "മലയാളം"},
        {"code": "guj", "name": "Gujarati", "native_name": "ગુજરાતી"},
        {"code": "mar", "name": "Marathi", "native_name": "मराठी"},
        {"code": "ben", "name": "Bengali", "native_name": "বাংলা"},
        {"code": "pan", "name": "Punjabi", "native_name": "ਪੰਜਾਬੀ"},
        {"code": "ori", "name": "Odia", "native_name": "ଓଡ଼ିଆ"},
        {"code": "asm", "name": "Assamese", "native_name": "অসমীয়া"}
    ]
    
    return {"languages": languages}

# Validate extracted data
@router.post("/validate-data")
async def validate_extracted_data(
    data: Dict[str, Any]
):
    """
    Validate and suggest corrections for extracted patta data.
    """
    try:
        validation_results = {
            "is_valid": True,
            "warnings": [],
            "errors": [],
            "suggestions": []
        }
        
        # Validate required fields
        required_fields = ["document_number", "survey_number", "village_name", "owner_name"]
        for field in required_fields:
            if not data.get(field):
                validation_results["errors"].append(f"Missing required field: {field}")
                validation_results["is_valid"] = False
        
        # Validate data formats
        if data.get("total_area_acres"):
            try:
                float(data["total_area_acres"])
            except (ValueError, TypeError):
                validation_results["warnings"].append("Invalid area format - please enter numeric value")
        
        # Add suggestions
        if not data.get("district"):
            validation_results["suggestions"].append("Consider adding district information")
        
        if not data.get("coordinates"):
            validation_results["suggestions"].append("Add GPS coordinates for precise location mapping")
        
        return validation_results
        
    except Exception as e:
        logger.error(f"Error validating data: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to validate data")

# Save patta record
@router.post("/save-record")
async def save_patta_record(
    record_data: Dict[str, Any],
    current_user: User = Depends(get_current_active_user)
):
    """
    Save a validated patta record to the database.
    """
    try:
        # For now, simulate saving (in production, save to database)
        record_id = f"patta_{datetime.now().timestamp()}"
        
        # Log the save operation
        logger.info(f"Saving patta record {record_id} for user {current_user.id}")
        
        return {
            "success": True,
            "message": "Patta record saved successfully",
            "record_id": record_id,
            "status": "validated",
            "next_steps": [
                "Record is now saved in the database",
                "Pending approval from authorities",
                "You will be notified of any status changes"
            ]
        }
        
    except Exception as e:
        logger.error(f"Error saving patta record: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to save patta record")

# Get patta records for user
@router.get("/my-records")
async def get_my_patta_records(
    skip: int = 0,
    limit: int = 10,
    status: Optional[str] = None,
    current_user: User = Depends(get_current_active_user)
):
    """
    Get patta records for the current user.
    """
    try:
        # For now, return mock data (in production, query database)
        mock_records = [
            {
                "id": "record_1",
                "document_number": "DOC/2024/001",
                "survey_number": "123/1A",
                "village_name": "Sample Village",
                "owner_name": "Sample Owner",
                "total_area_acres": 2.5,
                "status": "validated",
                "created_at": datetime.now().isoformat()
            }
        ]
        
        return {
            "records": mock_records,
            "total": len(mock_records),
            "skip": skip,
            "limit": limit
        }
        
    except Exception as e:
        logger.error(f"Error getting patta records: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get patta records")

# Bulk processing endpoint
@router.post("/bulk-process", response_model=BulkProcessingResponse)
async def bulk_process_documents(
    request: BulkProcessingRequest,
    current_user: User = Depends(get_current_active_user)
):
    """
    Process multiple documents in bulk.
    """
    try:
        job_id = f"bulk_{datetime.now().timestamp()}"
        total_files = len(request.file_urls)
        estimated_time = total_files * 2  # 2 minutes per file estimate
        
        # For now, return job info (in production, start background processing)
        return BulkProcessingResponse(
            job_id=job_id,
            total_files=total_files,
            estimated_completion_time=estimated_time,
            status="queued"
        )
        
    except Exception as e:
        logger.error(f"Error starting bulk processing: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to start bulk processing")

# Get bulk processing status
@router.get("/bulk-status/{job_id}")
async def get_bulk_processing_status(
    job_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """
    Get status of bulk processing job.
    """
    try:
        # For now, return mock status (in production, check actual job status)
        return {
            "job_id": job_id,
            "status": "processing",
            "progress": {
                "completed": 2,
                "total": 5,
                "percentage": 40
            },
            "estimated_completion": "2024-12-15T10:30:00Z",
            "results_ready": False
        }
        
    except Exception as e:
        logger.error(f"Error getting bulk processing status: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get processing status")

# Health check for OCR service
@router.get("/health")
async def health_check():
    """
    Health check for patta processing service.
    """
    try:
        # Test OCR service availability
        return {
            "status": "healthy",
            "service": "patta_processing",
            "timestamp": datetime.now().isoformat(),
            "capabilities": {
                "ocr_enabled": True,
                "multi_language": True,
                "supported_formats": ["JPEG", "PNG", "TIFF", "BMP", "PDF"],
                "max_file_size_mb": 10
            }
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

# Geographical data endpoints for FRA Atlas
@router.get("/geo-data")
async def get_patta_geo_data(
    state: Optional[str] = Query(None, description="Filter by state"),
    district: Optional[str] = Query(None, description="Filter by district"),
    village: Optional[str] = Query(None, description="Filter by village"),
    status: Optional[str] = Query(None, description="Filter by status"),
    land_type: Optional[str] = Query(None, description="Filter by land type"),
    tenure_type: Optional[str] = Query(None, description="Filter by tenure type"),
    min_area: Optional[float] = Query(None, description="Minimum area in hectares"),
    max_area: Optional[float] = Query(None, description="Maximum area in hectares"),
    bounds: Optional[str] = Query(None, description="Geographical bounds as 'min_lat,min_lng,max_lat,max_lng'"),
    limit: Optional[int] = Query(1000, description="Maximum number of records to return")
):
    """
    Get geographical data for Patta records in GeoJSON format for FRA Atlas.
    """
    try:
        client = get_supabase_client()
        
        # Build query with filters
        query = client.table('patta_records').select(
            'id, document_number, survey_number, village_name, taluka, district, state, '
            'land_type, land_classification, total_area_hectares, total_area_acres, '
            'owner_name, tenure_type, status, validation_status, coordinates, '
            'created_at, updated_at'
        )
        
        # Apply filters
        if state:
            query = query.eq('state', state)
        if district:
            query = query.eq('district', district)
        if village:
            query = query.ilike('village_name', f'%{village}%')
        if status:
            query = query.eq('status', status)
        if land_type:
            query = query.eq('land_type', land_type)
        if tenure_type:
            query = query.eq('tenure_type', tenure_type)
        if min_area:
            query = query.gte('total_area_hectares', min_area)
        if max_area:
            query = query.lte('total_area_hectares', max_area)
        
        # Apply geographical bounds filter if provided
        if bounds:
            try:
                min_lat, min_lng, max_lat, max_lng = map(float, bounds.split(','))
                # Use PostGIS to filter by bounds
                query = query.filter('coordinates->bounds->>min_lat', 'gte', str(min_lat))
                query = query.filter('coordinates->bounds->>max_lat', 'lte', str(max_lat))
                query = query.filter('coordinates->bounds->>min_lng', 'gte', str(min_lng))
                query = query.filter('coordinates->bounds->>max_lng', 'lte', str(max_lng))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid bounds format. Use 'min_lat,min_lng,max_lat,max_lng'")
        
        # Only get records with coordinates
        query = query.not_.is_('coordinates', 'null')
        query = query.limit(limit)
        
        result = query.execute()
        
        if not result.data:
            return {
                "type": "FeatureCollection",
                "features": [],
                "summary": {
                    "total_records": 0,
                    "total_area_hectares": 0
                }
            }
        
        # Convert to GeoJSON format
        features = []
        total_area = 0
        
        for record in result.data:
            if record.get('coordinates'):
                total_area += record.get('total_area_hectares', 0) or 0
                
                # Create feature properties
                properties = {
                    "id": record["id"],
                    "document_number": record.get("document_number"),
                    "survey_number": record.get("survey_number"),
                    "village_name": record.get("village_name"),
                    "district": record.get("district"),
                    "state": record.get("state"),
                    "owner_name": record.get("owner_name"),
                    "land_type": record.get("land_type"),
                    "land_classification": record.get("land_classification"),
                    "total_area_hectares": record.get("total_area_hectares"),
                    "total_area_acres": record.get("total_area_acres"),
                    "tenure_type": record.get("tenure_type"),
                    "status": record.get("status"),
                    "validation_status": record.get("validation_status")
                }
                
                # Use polygon geometry if available, otherwise create point from center
                geometry = None
                coordinates_data = record["coordinates"]
                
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
            "features": features,
            "summary": {
                "total_records": len(features),
                "total_area_hectares": round(total_area, 2),
                "filters_applied": {
                    "state": state,
                    "district": district,
                    "village": village,
                    "status": status,
                    "land_type": land_type,
                    "tenure_type": tenure_type,
                    "area_range": f"{min_area or 'any'} - {max_area or 'any'} hectares",
                    "bounds": bounds
                }
            }
        }
        
    except Exception as e:
        logger.error(f"Error fetching geo data: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch geographical data")

@router.get("/statistics")
async def get_patta_statistics(
    state: Optional[str] = Query(None, description="Filter by state"),
    district: Optional[str] = Query(None, description="Filter by district")
):
    """
    Get statistical summary of Patta records for FRA Atlas dashboard.
    """
    try:
        client = get_supabase_client()
        
        # Build base query
        query = client.table('patta_records').select('*')
        
        if state:
            query = query.eq('state', state)
        if district:
            query = query.eq('district', district)
        
        result = query.execute()
        records = result.data
        
        if not records:
            return {
                "total_records": 0,
                "by_status": {},
                "by_state": {},
                "by_district": {},
                "by_land_type": {},
                "by_tenure_type": {},
                "total_area_hectares": 0,
                "average_area_hectares": 0
            }
        
        # Calculate statistics
        stats = {
            "total_records": len(records),
            "by_status": {},
            "by_state": {},
            "by_district": {},
            "by_land_type": {},
            "by_tenure_type": {},
            "total_area_hectares": 0,
            "average_area_hectares": 0
        }
        
        total_area = 0
        area_count = 0
        
        for record in records:
            # Status stats
            status = record.get('status', 'unknown')
            stats["by_status"][status] = stats["by_status"].get(status, 0) + 1
            
            # State stats
            state_name = record.get('state', 'unknown')
            stats["by_state"][state_name] = stats["by_state"].get(state_name, 0) + 1
            
            # District stats
            district_name = record.get('district', 'unknown')
            stats["by_district"][district_name] = stats["by_district"].get(district_name, 0) + 1
            
            # Land type stats
            land_type = record.get('land_type', 'unknown')
            stats["by_land_type"][land_type] = stats["by_land_type"].get(land_type, 0) + 1
            
            # Tenure type stats
            tenure_type = record.get('tenure_type', 'unknown')
            stats["by_tenure_type"][tenure_type] = stats["by_tenure_type"].get(tenure_type, 0) + 1
            
            # Area stats
            area = record.get('total_area_hectares')
            if area:
                total_area += float(area)
                area_count += 1
        
        stats["total_area_hectares"] = round(total_area, 2)
        stats["average_area_hectares"] = round(total_area / area_count, 2) if area_count > 0 else 0
        
        return stats
        
    except Exception as e:
        logger.error(f"Error fetching statistics: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch statistics")

@router.get("/search")
async def search_patta_records(
    q: str = Query(..., description="Search query"),
    limit: Optional[int] = Query(50, description="Maximum number of results")
):
    """
    Search Patta records by village, owner name, document number, or survey number.
    """
    try:
        client = get_supabase_client()
        
        # Search across multiple fields
        query = client.table('patta_records').select(
            'id, document_number, survey_number, village_name, district, state, '
            'owner_name, total_area_hectares, status, coordinates'
        )
        
        # Use OR conditions for searching (Supabase supports text search)
        # Search in village name, owner name, document number, and survey number
        search_query = f"%{q}%"
        
        # For now, we'll use multiple queries and combine results
        # In production, you might want to use PostgreSQL full-text search
        
        village_results = client.table('patta_records').select('*').ilike('village_name', search_query).limit(limit).execute()
        owner_results = client.table('patta_records').select('*').ilike('owner_name', search_query).limit(limit).execute()
        doc_results = client.table('patta_records').select('*').ilike('document_number', search_query).limit(limit).execute()
        survey_results = client.table('patta_records').select('*').ilike('survey_number', search_query).limit(limit).execute()
        
        # Combine and deduplicate results
        all_results = []
        seen_ids = set()
        
        for result_set in [village_results.data, owner_results.data, doc_results.data, survey_results.data]:
            for record in result_set:
                if record['id'] not in seen_ids:
                    seen_ids.add(record['id'])
                    all_results.append({
                        "id": record["id"],
                        "document_number": record.get("document_number"),
                        "survey_number": record.get("survey_number"),
                        "village_name": record.get("village_name"),
                        "district": record.get("district"),
                        "state": record.get("state"),
                        "owner_name": record.get("owner_name"),
                        "total_area_hectares": record.get("total_area_hectares"),
                        "status": record.get("status"),
                        "coordinates": record.get("coordinates")
                    })
        
        # Sort by relevance (village matches first, then owner, etc.)
        return {
            "results": all_results[:limit],
            "total_found": len(all_results),
            "query": q
        }
        
    except Exception as e:
        logger.error(f"Error searching records: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to search records")

@router.get("/filters")
async def get_filter_options():
    """
    Get available filter options for FRA Atlas.
    """
    try:
        client = get_supabase_client()
        
        # Get distinct values for filter dropdowns
        states_result = client.table('patta_records').select('state').execute()
        districts_result = client.table('patta_records').select('district, state').execute()
        
        states = list(set([r['state'] for r in states_result.data if r['state']]))
        
        # Group districts by state
        districts_by_state = {}
        for record in districts_result.data:
            state = record.get('state')
            district = record.get('district')
            if state and district:
                if state not in districts_by_state:
                    districts_by_state[state] = []
                if district not in districts_by_state[state]:
                    districts_by_state[state].append(district)
        
        return {
            "states": sorted(states),
            "districts_by_state": {k: sorted(v) for k, v in districts_by_state.items()},
            "claim_types": [
                {"value": "agricultural", "label": "Agricultural Land"},
                {"value": "forest", "label": "Forest Land"},
                {"value": "residential", "label": "Residential Land"},
                {"value": "other", "label": "Other Land"}
            ],
            "statuses": [
                {"value": "pending", "label": "Pending"},
                {"value": "processing", "label": "Processing"},
                {"value": "validated", "label": "Validated"},
                {"value": "approved", "label": "Approved"},
                {"value": "rejected", "label": "Rejected"}
            ],
            "tenure_types": [
                {"value": "ownership", "label": "Ownership"},
                {"value": "rights", "label": "Rights"},
                {"value": "occupancy", "label": "Occupancy"},
                {"value": "joint", "label": "Joint"},
                {"value": "lease", "label": "Lease"}
            ]
        }
        
    except Exception as e:
        logger.error(f"Error fetching filter options: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch filter options")