"""Visit and Vitals schemas."""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


# ══════════════════════════════════════════════════════════════════════════════
# VISIT
# ══════════════════════════════════════════════════════════════════════════════


class VisitStatus(str, Enum):
    DRAFT = "Draft"
    FINALIZED = "Finalized"
    CANCELLED = "Cancelled"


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
    chief_complaint: Optional[str] = None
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
