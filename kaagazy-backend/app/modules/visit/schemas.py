"""Visit and Vitals Pydantic schemas."""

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
    notes: Optional[str] = None
    lab_tests: Optional[list[str]] = None
    advice: Optional[str] = None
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
    notes: Optional[str] = None
    lab_tests: Optional[list[str]] = None
    advice: Optional[str] = None
    ai_generated: Optional[bool] = None
    follow_up_date: Optional[date] = None


class VisitResponse(BaseModel):
    visit_id: UUID
    patient_id: UUID
    doctor_id: UUID
    visit_date: datetime
    status: VisitStatus
    visit_type: Optional[VisitType] = None
    chief_complaint: Optional[str] = None
    subjective: Optional[str] = None
    objective: Optional[str] = None
    history_present_illness: Optional[str] = None
    physical_examination: Optional[str] = None
    assessment: Optional[str] = None
    plan: Optional[str] = None
    note_soap: Optional[str] = None
    notes: Optional[str] = None
    lab_tests: Optional[list[str]] = None
    advice: Optional[str] = None
    ai_generated: bool = False
    follow_up_date: Optional[date] = None
    created_at: datetime
    updated_at: datetime
    finalized_at: Optional[datetime] = None
    finalized_by: Optional[UUID] = None
    sync_version: Optional[int] = None
    sync_status: Optional[str] = None
    device_id: Optional[UUID] = None
    last_synced_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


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
    bmi: Optional[Decimal] = None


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
    blood_sugar: Optional[Decimal] = None
    recorded_at: datetime
    recorded_by: Optional[UUID] = None

    model_config = ConfigDict(from_attributes=True)


class VitalsInlineCreate(BaseModel):
    """Vitals submitted at visit creation; visit_id is assigned by the server."""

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
    blood_sugar: Optional[Decimal] = None
    bmi: Optional[Decimal] = None


class VisitWithVitalsCreate(BaseModel):
    """Request body for POST /api/v1/visits. Status is always forced to Draft."""

    patient_id: UUID
    doctor_id: UUID
    visit_date: datetime
    visit_type: Optional[VisitType] = None
    chief_complaint: Optional[str] = None
    subjective: Optional[str] = None
    objective: Optional[str] = None
    history_present_illness: Optional[str] = None
    physical_examination: Optional[str] = None
    assessment: Optional[str] = None
    plan: Optional[str] = None
    note_soap: Optional[str] = None
    notes: Optional[str] = None
    lab_tests: Optional[list[str]] = None
    advice: Optional[str] = None
    ai_generated: bool = False
    follow_up_date: Optional[date] = None
    vitals: Optional[VitalsInlineCreate] = None


class VisitWithVitalsResponse(BaseModel):

    visit: VisitResponse
    vitals: Optional[VitalsResponse] = None


class SoapPatchUpdate(BaseModel):
    """Partial update for SOAP fields. Status changes use /finalize instead."""

    visit_type: Optional[VisitType] = None
    chief_complaint: Optional[str] = None
    subjective: Optional[str] = None
    objective: Optional[str] = None
    history_present_illness: Optional[str] = None
    physical_examination: Optional[str] = None
    assessment: Optional[str] = None
    plan: Optional[str] = None
    note_soap: Optional[str] = None
    notes: Optional[str] = None
    lab_tests: Optional[list[str]] = None
    advice: Optional[str] = None
    follow_up_date: Optional[date] = None
    ai_generated: Optional[bool] = None
    vitals: Optional[VitalsInlineCreate] = None
    # Optimistic lock token — omit to skip conflict checking.
    sync_version: Optional[int] = None


class VisitHistoryMeta(BaseModel):
    total: int
    page: int
    page_size: int


class VisitHistoryResponse(BaseModel):
    visits: list[VisitResponse]
    meta: VisitHistoryMeta


class VisitSummaryResponse(BaseModel):
    visit_id: UUID
    patient_id: UUID
    visit_date: datetime
    status: VisitStatus
    soap_summary: str
    vitals_summary: Optional[str] = None


# ══════════════════════════════════════════════════════════════════════════════
# VITALS — clinical warnings & trend
# ══════════════════════════════════════════════════════════════════════════════

class ClinicalWarning(BaseModel):
    field: str
    value: float
    message: str
    severity: str  # "warning" | "critical"


class VitalsWithWarningsResponse(BaseModel):
    vitals: VitalsResponse
    warnings: list[ClinicalWarning] = []


# ══════════════════════════════════════════════════════════════════════════════
# OFFLINE SYNC BATCH
# ══════════════════════════════════════════════════════════════════════════════

class SyncAction(str, Enum):
    create   = "create"
    patch    = "patch"
    finalize = "finalize"


class SyncOperation(BaseModel):
    """A single queued mutation from the client."""
    client_id:        str                   # idempotency key (UUID on client)
    action:           SyncAction
    visit_id:         Optional[str] = None  # required for patch / finalize
    payload:          dict                  # matches each endpoint's request body
    device_id:        Optional[str] = None
    client_timestamp: Optional[datetime] = None


class SyncOperationResult(BaseModel):
    client_id:    str
    success:      bool
    visit_id:     Optional[str] = None  # server-assigned for create
    sync_version: Optional[int] = None
    conflict:     bool = False
    error:        Optional[str] = None


class SyncBatchRequest(BaseModel):
    operations: list[SyncOperation]
    device_id:  str


class SyncBatchResponse(BaseModel):
    results:          list[SyncOperationResult]
    server_timestamp: datetime
    synced:           int
    conflicts:        int
    failed:           int


class VitalsWithDateResponse(BaseModel):
    vital_id: UUID
    visit_id: UUID
    visit_date: datetime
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
    blood_sugar: Optional[Decimal] = None

    model_config = ConfigDict(from_attributes=True)
