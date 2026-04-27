from datetime import datetime, time
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AvailabilityScheduleCreate(BaseModel):
    day_of_week: int = Field(..., ge=0, le=6, description="0=Monday, 6=Sunday")
    start_time: time
    end_time: time
    slot_duration_minutes: int = Field(15, ge=5, le=120)


class AvailabilityScheduleResponse(AvailabilityScheduleCreate):
    model_config = ConfigDict(from_attributes=True)
    schedule_id: UUID
    doctor_id: UUID
    is_active: bool


class DoctorCreate(BaseModel):
    name: str = Field(..., max_length=100)
    specialization: str = Field(..., max_length=100)
    department: str = Field(..., max_length=100)
    registration_number: Optional[str] = Field(None, max_length=50)
    qualifications: Optional[str] = Field(None, max_length=200)
    experience_years: Optional[int] = Field(None, ge=0, le=60)
    consultation_fee: Optional[int] = Field(None, ge=0)
    room_location: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    status: Optional[Literal["Present", "Break", "On Leave", "Absent", "Not Available"]] = "Present"
    availability_schedules: Optional[List[AvailabilityScheduleCreate]] = []


class DoctorUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    specialization: Optional[str] = Field(None, max_length=100)
    department: Optional[str] = Field(None, max_length=100)
    registration_number: Optional[str] = Field(None, max_length=50)
    qualifications: Optional[str] = Field(None, max_length=200)
    experience_years: Optional[int] = Field(None, ge=0, le=60)
    consultation_fee: Optional[int] = Field(None, ge=0)
    room_location: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    status: Optional[Literal["Present", "Break", "On Leave", "Absent", "Not Available"]] = None
    is_active: Optional[bool] = None
    availability_schedules: Optional[List[AvailabilityScheduleCreate]] = None


class DoctorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    doctor_id: UUID
    clinic_id: Optional[UUID]
    user_id: Optional[UUID]
    name: str
    specialization: str
    department: str
    registration_number: Optional[str]
    qualifications: Optional[str]
    experience_years: Optional[int]
    consultation_fee: Optional[int]
    room_location: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    status: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    availability_schedules: List[AvailabilityScheduleResponse] = []


class DoctorListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    doctor_id: UUID
    name: str
    specialization: str
    department: str
    registration_number: Optional[str]
    qualifications: Optional[str]
    experience_years: Optional[int]
    consultation_fee: Optional[int]
    room_location: Optional[str]
    status: str
    is_active: bool
    availability_schedules: List[AvailabilityScheduleResponse] = []
    
class DoctorStatusUpdate(BaseModel):
    status: Literal["Present", "Break", "On Leave", "Absent", "Not Available"]


class DoctorRosterItem(BaseModel):
    """Shape returned by GET /doctors/roster — everything RosterPage needs."""
    model_config = ConfigDict(from_attributes=True)

    doctor_id: UUID
    name: str
    specialization: str
    department: str
    status: str
    is_active: bool
    qualifications: Optional[str]
    experience_years: Optional[int]
    consultation_fee: Optional[int]
    room_location: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    availability_schedules: List[AvailabilityScheduleResponse] = []
class DoctorStatusUpdate(BaseModel):
    status: Literal["Present", "Break", "On Leave", "Absent"]