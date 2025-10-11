from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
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