from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.modules.patient.schemas import PhoneNumber


# ══════════════════════════════════════════════════════════════════════════════
# USER
# ══════════════════════════════════════════════════════════════════════════════


class UserRole(str, Enum):
    DOCTOR = "Doctor"
    RECEPTIONIST = "Receptionist"
    ADMIN = "Admin"


class UserCreate(BaseModel):
    user_id: UUID  # maps to Cognito user ID
    clinic_id: UUID
    email: EmailStr = Field(..., max_length=100)
    first_name: str = Field(..., max_length=50)
    last_name: str = Field(..., max_length=50)
    role: UserRole
    phone: Optional[PhoneNumber] = Field(None, max_length=20)


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = Field(None, max_length=100)
    first_name: Optional[str] = Field(None, max_length=50)
    last_name: Optional[str] = Field(None, max_length=50)
    role: Optional[UserRole] = None
    phone: Optional[PhoneNumber] = Field(None, max_length=20)
    is_active: Optional[bool] = None


class UserResponse(BaseModel):
    user_id: UUID
    clinic_id: UUID
    email: str
    first_name: str
    last_name: str
    role: UserRole
    phone: Optional[str] = None
    is_active: bool
    last_login: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
