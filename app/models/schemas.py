from pydantic import BaseModel, EmailStr, Field, HttpUrl
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from uuid import UUID
from enum import Enum
from decimal import Decimal

# Auth schemas
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenPayload(BaseModel):
    sub: Optional[str] = None
    exp: Optional[int] = None

# User schemas
class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    is_active: bool = True
    is_admin: bool = False

class UserCreate(UserBase):
    password: str

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None
    is_admin: Optional[bool] = None

class UserInDB(UserBase):
    id: UUID
    created_at: datetime
    updated_at: Optional[datetime] = None

class User(UserInDB):
    pass

# FRA (Forest Rights Act) schemas
class ForestRightType(str, Enum):
    INDIVIDUAL = "individual"
    COMMUNITY = "community"

class ForestRightStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"

class GeoLocation(BaseModel):
    latitude: float
    longitude: float
    geometry: Optional[Dict[str, Any]] = None

class ForestRightBase(BaseModel):
    title: str
    description: str
    type: ForestRightType
    area_hectares: float
    location: GeoLocation
    applicant_id: UUID
    status: ForestRightStatus = ForestRightStatus.PENDING

class ForestRightCreate(ForestRightBase):
    pass

class ForestRightUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    type: Optional[ForestRightType] = None
    area_hectares: Optional[float] = None
    location: Optional[GeoLocation] = None
    status: Optional[ForestRightStatus] = None

class ForestRightInDB(ForestRightBase):
    id: UUID
    created_at: datetime
    updated_at: Optional[datetime] = None

class ForestRight(ForestRightInDB):
    pass

# Scheme and Benefits schemas
class SchemeType(str, Enum):
    FINANCIAL = "financial"
    EDUCATIONAL = "educational"
    HEALTHCARE = "healthcare"
    LIVELIHOOD = "livelihood"
    INFRASTRUCTURE = "infrastructure"
    OTHER = "other"

class SchemeBase(BaseModel):
    name: str
    description: str
    type: SchemeType
    eligibility_criteria: str
    benefits: str
    application_process: str
    documents_required: List[str]
    start_date: datetime
    end_date: Optional[datetime] = None
    is_active: bool = True

class SchemeCreate(SchemeBase):
    pass

class SchemeUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    type: Optional[SchemeType] = None
    eligibility_criteria: Optional[str] = None
    benefits: Optional[str] = None
    application_process: Optional[str] = None
    documents_required: Optional[List[str]] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_active: Optional[bool] = None

class SchemeInDB(SchemeBase):
    id: UUID
    created_at: datetime
    updated_at: Optional[datetime] = None

class Scheme(SchemeInDB):
    pass

# Resource schemas
class ResourceType(str, Enum):
    DOCUMENT = "document"
    VIDEO = "video"
    AUDIO = "audio"
    LINK = "link"
    OTHER = "other"

class ResourceBase(BaseModel):
    title: str
    description: str
    type: ResourceType
    url: HttpUrl
    language: str
    tags: List[str] = []
    is_featured: bool = False

class ResourceCreate(ResourceBase):
    pass

class ResourceUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    type: Optional[ResourceType] = None
    url: Optional[HttpUrl] = None
    language: Optional[str] = None
    tags: Optional[List[str]] = None
    is_featured: Optional[bool] = None

class ResourceInDB(ResourceBase):
    id: UUID
    created_at: datetime
    updated_at: Optional[datetime] = None

class Resource(ResourceInDB):
    pass

# Feedback schemas
class FeedbackType(str, Enum):
    BUG = "bug"
    FEATURE_REQUEST = "feature_request"
    GENERAL = "general"
    QUESTION = "question"

class FeedbackBase(BaseModel):
    user_id: Optional[UUID] = None
    type: FeedbackType
    subject: str
    message: str
    email: EmailStr
    rating: Optional[int] = Field(None, ge=1, le=5)

class FeedbackCreate(FeedbackBase):
    pass

class FeedbackInDB(FeedbackBase):
    id: UUID
    created_at: datetime
    is_resolved: bool = False
    resolved_at: Optional[datetime] = None

class Feedback(FeedbackInDB):
    pass

# LLM Query schemas
class QueryBase(BaseModel):
    user_id: Optional[UUID] = None
    query_text: str
    context: Optional[Dict[str, Any]] = None

class QueryCreate(QueryBase):
    pass

class QueryResponse(BaseModel):
    response_text: str
    sources: Optional[List[Dict[str, Any]]] = None
    confidence_score: Optional[float] = None

class QueryInDB(QueryBase):
    id: UUID
    created_at: datetime
    response: Optional[QueryResponse] = None

class Query(QueryInDB):
    pass

# Patta Document schemas
class PattaStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    EXTRACTED = "extracted"
    VALIDATED = "validated"
    APPROVED = "approved"
    REJECTED = "rejected"

class ValidationStatus(str, Enum):
    PENDING = "pending"
    MANUAL_REVIEW = "manual_review"
    VALIDATED = "validated"
    CORRECTED = "corrected"

class LandType(str, Enum):
    AGRICULTURAL = "agricultural"
    NON_AGRICULTURAL = "non_agricultural"
    FOREST = "forest"
    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"
    INDUSTRIAL = "industrial"
    OTHER = "other"

class LandClassification(str, Enum):
    WET = "wet"
    DRY = "dry"
    GARDEN = "garden"
    ORCHARD = "orchard"
    WASTELAND = "wasteland"
    FALLOW = "fallow"
    OTHER = "other"

class TenureType(str, Enum):
    OWNERSHIP = "ownership"
    LEASE = "lease"
    RIGHTS = "rights"
    OCCUPANCY = "occupancy"
    JOINT = "joint"
    OTHER = "other"

class PattaCoordinates(BaseModel):
    polygon: Optional[Dict[str, Any]] = None
    bounds: Optional[Dict[str, Any]] = None
    points: Optional[List[Dict[str, float]]] = None

class OCRExtractionData(BaseModel):
    raw_text: str
    structured_data: Dict[str, Any]
    bounding_boxes: Optional[Dict[str, Any]] = None
    confidence_scores: Optional[Dict[str, float]] = None

class PattaRecordBase(BaseModel):
    # Document metadata
    document_number: Optional[str] = None
    survey_number: Optional[str] = None
    sub_division: Optional[str] = None
    village_name: Optional[str] = None
    taluka: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    
    # Land details
    land_type: Optional[LandType] = None
    land_classification: Optional[LandClassification] = None
    total_area_acres: Optional[Decimal] = None
    total_area_hectares: Optional[Decimal] = None
    cultivable_area_acres: Optional[Decimal] = None
    non_cultivable_area_acres: Optional[Decimal] = None
    
    # Owner details
    owner_name: Optional[str] = None
    father_name: Optional[str] = None
    owner_address: Optional[str] = None
    owner_caste: Optional[str] = None
    owner_occupation: Optional[str] = None
    
    # Coordinates and spatial data
    coordinates: Optional[PattaCoordinates] = None
    
    # Rights and tenure details
    tenure_type: Optional[TenureType] = None
    tenure_period: Optional[str] = None
    rights_description: Optional[str] = None
    restrictions: Optional[str] = None
    
    # Revenue details
    revenue_survey_number: Optional[str] = None
    khata_number: Optional[str] = None
    khatauni_number: Optional[str] = None
    assessment_number: Optional[str] = None
    annual_revenue: Optional[Decimal] = None
    
    # Additional metadata
    document_date: Optional[date] = None
    registration_date: Optional[date] = None
    last_updated_date: Optional[date] = None
    remarks: Optional[str] = None
    tags: Optional[List[str]] = []

class PattaRecordCreate(PattaRecordBase):
    # Document processing metadata
    original_document_url: Optional[str] = None
    processed_image_url: Optional[str] = None
    ocr_text: Optional[str] = None
    ocr_language: Optional[str] = None
    ocr_confidence: Optional[Decimal] = None
    extraction_metadata: Optional[Dict[str, Any]] = None
    
    # Validation and status
    status: PattaStatus = PattaStatus.PENDING
    validation_status: ValidationStatus = ValidationStatus.PENDING
    validation_notes: Optional[str] = None
    manually_corrected_fields: Optional[List[str]] = []

class PattaRecordUpdate(BaseModel):
    # All fields from base as optional for updates
    document_number: Optional[str] = None
    survey_number: Optional[str] = None
    sub_division: Optional[str] = None
    village_name: Optional[str] = None
    taluka: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    
    land_type: Optional[LandType] = None
    land_classification: Optional[LandClassification] = None
    total_area_acres: Optional[Decimal] = None
    total_area_hectares: Optional[Decimal] = None
    cultivable_area_acres: Optional[Decimal] = None
    non_cultivable_area_acres: Optional[Decimal] = None
    
    owner_name: Optional[str] = None
    father_name: Optional[str] = None
    owner_address: Optional[str] = None
    owner_caste: Optional[str] = None
    owner_occupation: Optional[str] = None
    
    coordinates: Optional[PattaCoordinates] = None
    
    tenure_type: Optional[TenureType] = None
    tenure_period: Optional[str] = None
    rights_description: Optional[str] = None
    restrictions: Optional[str] = None
    
    revenue_survey_number: Optional[str] = None
    khata_number: Optional[str] = None
    khatauni_number: Optional[str] = None
    assessment_number: Optional[str] = None
    annual_revenue: Optional[Decimal] = None
    
    document_date: Optional[date] = None
    registration_date: Optional[date] = None
    last_updated_date: Optional[date] = None
    remarks: Optional[str] = None
    tags: Optional[List[str]] = None
    
    status: Optional[PattaStatus] = None
    validation_status: Optional[ValidationStatus] = None
    validation_notes: Optional[str] = None
    manually_corrected_fields: Optional[List[str]] = None

class PattaRecordInDB(PattaRecordBase):
    id: UUID
    
    # Document processing metadata
    original_document_url: Optional[str] = None
    processed_image_url: Optional[str] = None
    ocr_text: Optional[str] = None
    ocr_language: Optional[str] = None
    ocr_confidence: Optional[Decimal] = None
    extraction_metadata: Optional[Dict[str, Any]] = None
    
    # Validation and status
    status: PattaStatus
    validation_status: ValidationStatus
    validation_notes: Optional[str] = None
    manually_corrected_fields: Optional[List[str]] = []
    
    # System metadata
    created_by: Optional[UUID] = None
    updated_by: Optional[UUID] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

class PattaRecord(PattaRecordInDB):
    pass

# OCR Processing schemas
class OCRLanguage(str, Enum):
    ENGLISH = "eng"
    HINDI = "hin"
    TELUGU = "tel"
    TAMIL = "tam"
    KANNADA = "kan"
    MALAYALAM = "mal"
    GUJARATI = "guj"
    MARATHI = "mar"
    BENGALI = "ben"
    PUNJABI = "pan"
    ORIYA = "ori"
    ASSAMESE = "asm"

class OCRProcessingMode(str, Enum):
    DOCUMENT = "document"
    HANDWRITTEN = "handwritten"
    MIXED = "mixed"

class OCRProcessRequest(BaseModel):
    image_data: str  # Base64 encoded image
    language: OCRLanguage = OCRLanguage.ENGLISH
    processing_mode: OCRProcessingMode = OCRProcessingMode.DOCUMENT
    enhance_image: bool = True

class OCRProcessResponse(BaseModel):
    extracted_text: str
    structured_data: Dict[str, Any]
    confidence_score: float
    processing_time: float
    bounding_boxes: Optional[Dict[str, Any]] = None
    suggested_corrections: Optional[Dict[str, str]] = None

class PattaOCRExtractionBase(BaseModel):
    patta_record_id: UUID
    ocr_engine: str
    language_code: OCRLanguage
    processing_mode: Optional[OCRProcessingMode] = None
    raw_text: str
    structured_data: Dict[str, Any]
    bounding_boxes: Optional[Dict[str, Any]] = None
    confidence_scores: Optional[Dict[str, float]] = None
    processing_time_seconds: Optional[Decimal] = None
    image_preprocessing_applied: Optional[List[str]] = []
    errors_encountered: Optional[List[str]] = []
    version_number: int = 1
    is_active: bool = True

class PattaOCRExtractionCreate(PattaOCRExtractionBase):
    pass

class PattaOCRExtractionInDB(PattaOCRExtractionBase):
    id: UUID
    created_at: datetime

class PattaOCRExtraction(PattaOCRExtractionInDB):
    pass

# File upload schemas
class FileUploadResponse(BaseModel):
    file_id: str
    file_url: str
    file_size: int
    mime_type: str
    upload_timestamp: datetime

# Bulk processing schemas
class BulkProcessingRequest(BaseModel):
    file_urls: List[str]
    default_language: OCRLanguage = OCRLanguage.ENGLISH
    processing_mode: OCRProcessingMode = OCRProcessingMode.DOCUMENT
    auto_validate: bool = False

class BulkProcessingResponse(BaseModel):
    job_id: str
    total_files: int
    estimated_completion_time: int  # in minutes
    status: str

# Insights and Analytics schemas
class MonthlyStatistic(BaseModel):
    state: str
    district: Optional[str] = None
    month: int = Field(..., ge=1, le=12)
    year: int
    claims_submitted: int = 0
    claims_verified: int = 0
    claims_granted: int = 0
    claims_rejected: int = 0
    avg_processing_days: Optional[float] = None

class DistrictPerformance(BaseModel):
    state: str
    district: str
    month: int = Field(..., ge=1, le=12)
    year: int
    efficiency_score: Optional[float] = Field(None, ge=0, le=100)
    improvement_percentage: Optional[float] = None
    total_villages: int
    villages_covered: int
    coverage_percentage: Optional[float] = Field(None, ge=0, le=100)
    claims_processed: int = 0

class StateGeoData(BaseModel):
    state_name: str
    state_code: str
    geojson: Dict[str, Any]
    total_claims: int = 0
    verified_claims: int = 0
    granted_claims: int = 0
    coverage_percentage: Optional[float] = Field(None, ge=0, le=100)

class KPIResponse(BaseModel):
    total_submitted: int
    total_verified: int
    total_granted: int
    avg_turnaround_days: float
    submitted_change_pct: float
    verified_change_pct: float
    granted_change_pct: float
    turnaround_change_pct: float

class MonthlyTrendData(BaseModel):
    month: str
    submitted: int
    verified: int
    granted: int

class StateComparisonData(BaseModel):
    state: str
    submitted: int
    verified: int
    granted: int
    efficiency: float

class TopDistrictData(BaseModel):
    district: str
    improvement: str
    claims: int