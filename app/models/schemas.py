from pydantic import BaseModel, EmailStr, Field, HttpUrl
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID
from enum import Enum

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