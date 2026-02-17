from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.modules.patient.schemas import PhoneNumber


# ══════════════════════════════════════════════════════════════════════════════
# CLINIC
# ══════════════════════════════════════════════════════════════════════════════


class ClinicCreate(BaseModel):
    name: str = Field(..., max_length=100)
    address: Optional[str] = None
    phone: Optional[PhoneNumber] = Field(None, max_length=20)
    email: Optional[EmailStr] = Field(None, max_length=100)
    license_number: Optional[str] = Field(None, max_length=50)


class ClinicUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    address: Optional[str] = None
    phone: Optional[PhoneNumber] = Field(None, max_length=20)
    email: Optional[EmailStr] = Field(None, max_length=100)
    license_number: Optional[str] = Field(None, max_length=50)
    is_active: Optional[bool] = None


class ClinicResponse(BaseModel):
    clinic_id: UUID
    name: str
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    license_number: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
