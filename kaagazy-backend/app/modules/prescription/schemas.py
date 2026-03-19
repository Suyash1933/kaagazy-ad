"""Prescription and Medication Pydantic schemas."""

from datetime import date, datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class PrescriptionStatus(str, Enum):
    DRAFT = "Draft"
    ACTIVE = "Active"
    DISCONTINUED = "Discontinued"


# ── Medication ────────────────────────────────────────────────────────────────

class MedicationCreate(BaseModel):
    drug_id: Optional[UUID] = None
    name: str
    dosage: str
    frequency: str
    route: Optional[str] = None
    duration: Optional[str] = None
    quantity: Optional[int] = None
    refills_allowed: int = 0
    instructions: Optional[str] = None


class MedicationResponse(BaseModel):
    medication_id: UUID
    prescription_id: UUID
    drug_id: Optional[UUID] = None
    name: str
    dosage: str
    frequency: str
    route: Optional[str] = None
    duration: Optional[str] = None
    quantity: Optional[int] = None
    refills_allowed: int
    instructions: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ── Prescription ──────────────────────────────────────────────────────────────

class PrescriptionCreate(BaseModel):
    notes: Optional[str] = None
    valid_until: Optional[date] = None
    medications: list[MedicationCreate]


class PrescriptionUpdate(BaseModel):
    """PUT body — replaces the medication list in-place.
    Empty medications list transitions the prescription to Discontinued."""
    notes: Optional[str] = None
    observation: Optional[str] = None
    valid_until: Optional[date] = None
    medications: list[MedicationCreate] = []


class PrescriptionObservationUpdate(BaseModel):
    """PATCH body — update observation text only."""
    observation: str


class PrescriptionResponse(BaseModel):
    prescription_id: UUID
    visit_id: UUID
    prescribed_by: UUID
    prescribed_at: datetime
    status: PrescriptionStatus
    valid_until: Optional[date] = None
    pdf_s3_key: Optional[str] = None
    warnings_flagged: bool
    warning_details: Optional[str] = None
    notes: Optional[str] = None
    observation: Optional[str] = None
    created_at: datetime
    medications: list[MedicationResponse] = []

    model_config = ConfigDict(from_attributes=True)
