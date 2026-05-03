from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.validators import PhoneNumber
from app.modules.user.schemas import OnboardingStatus


class ClinicCreate(BaseModel):
    name: str = Field(..., max_length=100)
    location: str = Field(..., max_length=200)
    company_size: Optional[str] = Field(None, max_length=50)
    website: Optional[str] = Field(None, max_length=200)
    address: Optional[str] = Field(None, max_length=500)
    phone: Optional[PhoneNumber] = Field(None, max_length=20)
    email: Optional[EmailStr] = Field(None, max_length=100)
    license_number: Optional[str] = Field(None, max_length=100)


class ClinicUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    location: Optional[str] = Field(None, max_length=200)
    company_size: Optional[str] = Field(None, max_length=50)
    website: Optional[str] = Field(None, max_length=200)
    address: Optional[str] = Field(None, max_length=500)
    phone: Optional[PhoneNumber] = Field(None, max_length=20)
    email: Optional[EmailStr] = Field(None, max_length=100)
    license_number: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None


class ClinicDocumentUrls(BaseModel):
    """Used internally to write S3 document URLs onto the clinic record."""
    doc_aadhar_url: Optional[str] = None
    doc_medical_registration_url: Optional[str] = None
    doc_medical_degree_url: Optional[str] = None
    doc_experience_url: Optional[str] = None


class PresignedUrlEntry(BaseModel):
    upload_url: Optional[str] = None   # None = dev mode, skip actual upload
    s3_key: str


class DocumentPresignedUrlSet(BaseModel):
    doc_aadhar: PresignedUrlEntry
    doc_medical_registration: PresignedUrlEntry
    doc_medical_degree: PresignedUrlEntry
    doc_experience: PresignedUrlEntry
    s3_enabled: bool


class DocumentConfirmRequest(BaseModel):
    # Maps field name (e.g. "doc_aadhar") to the s3_key that was uploaded
    uploaded_keys: dict[str, str] = Field(default_factory=dict)


class ClinicResponse(BaseModel):
    clinic_id: UUID
    name: str
    location: str
    company_size: Optional[str] = None
    website: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    license_number: Optional[str] = None
    onboarding_status: OnboardingStatus
    doc_aadhar_url: Optional[str] = None
    doc_medical_registration_url: Optional[str] = None
    doc_medical_degree_url: Optional[str] = None
    doc_experience_url: Optional[str] = None
    is_active: bool = True
    created_by: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
