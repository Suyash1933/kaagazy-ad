from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.validators import PhoneNumber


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
    is_active: bool = True
    created_by: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
