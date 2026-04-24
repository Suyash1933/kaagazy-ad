"""Pydantic schemas for the Appointment module."""

from datetime import datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ── Allowed status values ──────────────────────────────────────────────────────

AppointmentStatus = Literal[
    "scheduled", "confirmed", "in_progress", "completed", "cancelled", "no_show"
]

VALID_STATUSES: frozenset[str] = frozenset(AppointmentStatus.__args__)  # type: ignore[attr-defined]

# Valid forward transitions
STATUS_TRANSITIONS: dict[str, list[str]] = {
    "scheduled":  ["confirmed", "cancelled"],
    "confirmed":  ["in_progress", "cancelled", "no_show"],
    "in_progress": ["completed", "cancelled"],
    "completed":  [],
    "cancelled":  [],
    "no_show":    [],
}


# ── Slot schemas ───────────────────────────────────────────────────────────────

class SlotCreate(BaseModel):
    doctor_id: UUID
    start_time: datetime
    end_time: datetime
    capacity: int = Field(1, ge=1)


class SlotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slot_id: UUID
    doctor_id: UUID
    clinic_id: UUID
    start_time: datetime
    end_time: datetime
    capacity: int
    booked_count: int
    is_blocked: bool
    created_at: datetime

    @property
    def is_available(self) -> bool:
        return not self.is_blocked and self.booked_count < self.capacity

    @property
    def available_capacity(self) -> int:
        return max(0, self.capacity - self.booked_count)


# ── Appointment schemas ────────────────────────────────────────────────────────

class AppointmentCreate(BaseModel):
    patient_id: UUID
    doctor_id: UUID
    slot_id: UUID
    notes: Optional[str] = None


class AppointmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    appointment_id: UUID
    clinic_id: UUID
    patient_id: UUID
    doctor_id: UUID
    slot_id: UUID
    status: str
    notes: Optional[str]
    cancellation_reason: Optional[str]
    cancelled_at: Optional[datetime]
    cancelled_by: Optional[UUID]          # FIX: was missing
    rescheduled_to_id: Optional[UUID]
    arrived_at: Optional[datetime]
    visit_id: Optional[UUID]
    booked_by: Optional[UUID]
    created_at: datetime
    updated_at: datetime


class AppointmentListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    appointment_id: UUID
    patient_id: UUID
    doctor_id: UUID
    slot_id: UUID
    status: str
    cancellation_reason: Optional[str]
    arrived_at: Optional[datetime]
    visit_id: Optional[UUID]
    booked_by: Optional[UUID]
    created_at: datetime


class AppointmentCancelRequest(BaseModel):
    cancellation_reason: str = Field(
        ..., min_length=1, description="Required reason for cancellation"
    )


class AppointmentRescheduleRequest(BaseModel):
    new_slot_id: UUID
    notes: Optional[str] = None


class AppointmentCheckinResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    appointment_id: UUID
    status: str
    arrived_at: Optional[datetime]


# ── Waitlist schemas ───────────────────────────────────────────────────────────

class WaitlistEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    waitlist_id: UUID
    clinic_id: UUID
    slot_id: UUID
    patient_id: UUID
    doctor_id: UUID
    position: int
    notes: Optional[str]
    is_active: bool
    added_by: Optional[UUID]
    created_at: datetime