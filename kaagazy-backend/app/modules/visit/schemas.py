"""Visit and Vitals schemas.

Original schemas (VisitCreate, VisitUpdate, VisitResponse, VitalsCreate,
VitalsUpdate, VitalsResponse) are unchanged.

Additive schemas added per-PR:
  PR-2: VitalsInlineCreate, VisitWithVitalsCreate, VisitWithVitalsResponse
  PR-3: SoapPatchUpdate
  PR-5: VisitHistoryMeta, VisitHistoryResponse
  PR-6: VisitSummaryResponse
  PR-8: sync fields added to VisitResponse (optional, backward-compatible)
  PR-9: visit_type, subjective, objective fields added (SOAP alignment)
"""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ══════════════════════════════════════════════════════════════════════════════
# VISIT
# ══════════════════════════════════════════════════════════════════════════════


class VisitStatus(str, Enum):
    DRAFT = "Draft"
    FINALIZED = "Finalized"
    CANCELLED = "Cancelled"


class VisitType(str, Enum):
    """Categorises the clinical encounter type."""
    OPD = "OPD"                    # Out-Patient Department
    IPD = "IPD"                    # In-Patient Department
    EMERGENCY = "Emergency"
    FOLLOW_UP = "Follow-up"
    TELECONSULT = "Teleconsult"


class VisitCreate(BaseModel):
    patient_id: UUID
    doctor_id: UUID
    visit_date: datetime
    status: VisitStatus = VisitStatus.DRAFT
    chief_complaint: Optional[str] = None
    history_present_illness: Optional[str] = None
    physical_examination: Optional[str] = None
    assessment: Optional[str] = None
    plan: Optional[str] = None
    note_soap: Optional[str] = None
    ai_generated: bool = False
    follow_up_date: Optional[date] = None


class VisitUpdate(BaseModel):
    doctor_id: Optional[UUID] = None
    visit_date: Optional[datetime] = None
    status: Optional[VisitStatus] = None
    chief_complaint: Optional[str] = None
    history_present_illness: Optional[str] = None
    physical_examination: Optional[str] = None
    assessment: Optional[str] = None
    plan: Optional[str] = None
    note_soap: Optional[str] = None
    ai_generated: Optional[bool] = None
    follow_up_date: Optional[date] = None


class VisitResponse(BaseModel):
    visit_id: UUID
    patient_id: UUID
    doctor_id: UUID
    visit_date: datetime
    status: VisitStatus
    # PR-9: visit_type — categorises the encounter (OPD, IPD, Emergency, etc.)
    visit_type: Optional[VisitType] = None
    chief_complaint: Optional[str] = None
    # PR-9: subjective — S in SOAP (patient-reported symptoms / HPI)
    subjective: Optional[str] = None
    # PR-9: objective — O in SOAP (clinician observations / physical exam findings)
    objective: Optional[str] = None
    history_present_illness: Optional[str] = None
    physical_examination: Optional[str] = None
    assessment: Optional[str] = None
    plan: Optional[str] = None
    note_soap: Optional[str] = None
    ai_generated: bool = False
    follow_up_date: Optional[date] = None
    created_at: datetime
    updated_at: datetime
    finalized_at: Optional[datetime] = None
    finalized_by: Optional[UUID] = None
    # PR-8: Offline sync fields — None for visits created before the feature landed.
    sync_version: Optional[int] = None
    sync_status: Optional[str] = None
    device_id: Optional[UUID] = None
    last_synced_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# ══════════════════════════════════════════════════════════════════════════════
# VITALS
# ══════════════════════════════════════════════════════════════════════════════


class TemperatureUnit(str, Enum):
    CELSIUS = "Celsius"
    FAHRENHEIT = "Fahrenheit"


class WeightUnit(str, Enum):
    KG = "kg"
    LBS = "lbs"


class HeightUnit(str, Enum):
    CM = "cm"
    INCHES = "inches"


class VitalsCreate(BaseModel):
    visit_id: UUID
    blood_pressure_systolic: Optional[int] = None
    blood_pressure_diastolic: Optional[int] = None
    heart_rate: Optional[int] = None
    respiratory_rate: Optional[int] = None
    temperature: Optional[Decimal] = None
    temperature_unit: Optional[TemperatureUnit] = None
    oxygen_saturation: Optional[int] = None
    weight: Optional[Decimal] = None
    weight_unit: Optional[WeightUnit] = None
    height: Optional[Decimal] = None
    height_unit: Optional[HeightUnit] = None
    notes: Optional[str] = None


class VitalsUpdate(BaseModel):
    blood_pressure_systolic: Optional[int] = None
    blood_pressure_diastolic: Optional[int] = None
    heart_rate: Optional[int] = None
    respiratory_rate: Optional[int] = None
    temperature: Optional[Decimal] = None
    temperature_unit: Optional[TemperatureUnit] = None
    oxygen_saturation: Optional[int] = None
    weight: Optional[Decimal] = None
    weight_unit: Optional[WeightUnit] = None
    height: Optional[Decimal] = None
    height_unit: Optional[HeightUnit] = None
    notes: Optional[str] = None


class VitalsResponse(BaseModel):
    vital_id: UUID
    visit_id: UUID
    blood_pressure_systolic: Optional[int] = None
    blood_pressure_diastolic: Optional[int] = None
    heart_rate: Optional[int] = None
    respiratory_rate: Optional[int] = None
    temperature: Optional[Decimal] = None
    temperature_unit: Optional[TemperatureUnit] = None
    oxygen_saturation: Optional[int] = None
    weight: Optional[Decimal] = None
    weight_unit: Optional[WeightUnit] = None
    height: Optional[Decimal] = None
    height_unit: Optional[HeightUnit] = None
    bmi: Optional[Decimal] = None
    recorded_at: datetime
    recorded_by: Optional[UUID] = None
    notes: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# ══════════════════════════════════════════════════════════════════════════════
# PR-2: Create Visit schemas
# ══════════════════════════════════════════════════════════════════════════════


class VitalsInlineCreate(BaseModel):
    """Vitals submitted at visit creation.

    Identical to VitalsCreate but without visit_id — the server assigns it
    atomically during visit creation so the caller never needs to supply it.
    """

    blood_pressure_systolic: Optional[int] = Field(None, ge=0, le=400)
    blood_pressure_diastolic: Optional[int] = Field(None, ge=0, le=400)
    heart_rate: Optional[int] = Field(None, ge=0, le=300)
    respiratory_rate: Optional[int] = Field(None, ge=0, le=100)
    temperature: Optional[Decimal] = None
    temperature_unit: Optional[TemperatureUnit] = None
    oxygen_saturation: Optional[int] = Field(None, ge=0, le=100)
    weight: Optional[Decimal] = None
    weight_unit: Optional[WeightUnit] = None
    height: Optional[Decimal] = None
    height_unit: Optional[HeightUnit] = None
    notes: Optional[str] = None


class VisitWithVitalsCreate(BaseModel):
    """Request body for POST /api/v1/visits.

    Status is always forced to Draft by the server — callers cannot override it.
    PR-9: visit_type, subjective, objective added for full SOAP alignment.
    """

    patient_id: UUID
    doctor_id: UUID
    visit_date: datetime
    # PR-9: encounter categorisation
    visit_type: Optional[VisitType] = None
    chief_complaint: Optional[str] = None
    # PR-9: S — Subjective (patient-reported symptoms / history of present illness)
    subjective: Optional[str] = None
    # PR-9: O — Objective (clinician observations / physical examination findings)
    objective: Optional[str] = None
    history_present_illness: Optional[str] = None
    physical_examination: Optional[str] = None
    assessment: Optional[str] = None
    plan: Optional[str] = None
    note_soap: Optional[str] = None
    ai_generated: bool = False
    follow_up_date: Optional[date] = None
    vitals: Optional[VitalsInlineCreate] = None


class VisitWithVitalsResponse(BaseModel):
    """Response for POST /api/v1/visits — visit and its vitals together."""

    visit: VisitResponse
    vitals: Optional[VitalsResponse] = None


# ══════════════════════════════════════════════════════════════════════════════
# PR-3: SOAP PATCH schema
# ══════════════════════════════════════════════════════════════════════════════


class SoapPatchUpdate(BaseModel):
    """Partial update restricted to SOAP narrative and scheduling fields.

    Status transitions are intentionally excluded — use the /finalize endpoint.
    patient_id and doctor_id are intentionally excluded — structural fields
    must not change after a visit is created.
    PR-9: visit_type, subjective, objective added.
    """

    # PR-9: allow changing encounter type post-creation
    visit_type: Optional[VisitType] = None
    chief_complaint: Optional[str] = None
    # PR-9: S — Subjective
    subjective: Optional[str] = None
    # PR-9: O — Objective
    objective: Optional[str] = None
    history_present_illness: Optional[str] = None
    physical_examination: Optional[str] = None
    assessment: Optional[str] = None
    plan: Optional[str] = None
    note_soap: Optional[str] = None
    follow_up_date: Optional[date] = None
    ai_generated: Optional[bool] = None
    # PR-A3: Optimistic lock token — send the version you last read.
    # Server returns HTTP 409 if the DB version has advanced since then.
    # Omit (None) to skip conflict checking (backward-compatible with clients
    # that don't implement optimistic locking).
    sync_version: Optional[int] = None


# ══════════════════════════════════════════════════════════════════════════════
# PR-5: Pagination schemas
# ══════════════════════════════════════════════════════════════════════════════


class VisitHistoryMeta(BaseModel):
    total: int
    page: int
    page_size: int


class VisitHistoryResponse(BaseModel):
    visits: list[VisitResponse]
    meta: VisitHistoryMeta


# ══════════════════════════════════════════════════════════════════════════════
# PR-6: Summary schema
# ══════════════════════════════════════════════════════════════════════════════


class VisitSummaryResponse(BaseModel):
    visit_id: UUID
    patient_id: UUID
    visit_date: datetime
    status: VisitStatus
    soap_summary: str
    vitals_summary: Optional[str] = None
