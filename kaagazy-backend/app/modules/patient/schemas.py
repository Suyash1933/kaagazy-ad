from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Annotated, Optional
from uuid import UUID

import phonenumbers
from phonenumbers.phonenumberutil import NumberParseException
from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    AfterValidator,
    computed_field,
    field_validator,
    model_validator,
)


# ── Shared validators / types ──────────────────────────────────────────────────


def validate_phone_number(v: Optional[str]) -> Optional[str]:
    if not v:
        return v
    try:
        parsed_number = phonenumbers.parse(v, "IN")
        if not phonenumbers.is_valid_number(parsed_number):
            raise ValueError("Invalid phone number")
        return phonenumbers.format_number(
            parsed_number, phonenumbers.PhoneNumberFormat.E164
        )
    except NumberParseException:
        raise ValueError("Invalid phone number format")


def validate_aadhar(v: str) -> str:
    if not v.isdigit() or len(v) != 12:
        raise ValueError("Aadhar number must be a 12-digit numeric string")
    return v


PhoneNumber = Annotated[str, AfterValidator(validate_phone_number)]
AadharNumber = Annotated[str, AfterValidator(validate_aadhar)]


class Gender(str, Enum):
    MALE = "Male"
    FEMALE = "Female"
    OTHER = "Other"


class AllergySeverity(str, Enum):
    MILD = "Mild"
    MODERATE = "Moderate"
    SEVERE = "Severe"


# ══════════════════════════════════════════════════════════════════════════════
# 1. PATIENT (core)
# ══════════════════════════════════════════════════════════════════════════════


class PatientCreate(BaseModel):
    clinic_id: UUID
    title: Optional[str] = Field(None, max_length=10)
    first_name: str = Field(..., max_length=50)
    last_name: str = Field(..., max_length=50)
    date_of_birth: date
    gender: Gender
    blood_group: Optional[str] = Field(None, max_length=5)
    marital_status: Optional[str] = Field(None, max_length=20)
    occupation: Optional[str] = Field(None, max_length=100)
    company: Optional[str] = Field(None, max_length=100)
    contact_number: PhoneNumber = Field(..., max_length=20)
    photo_s3_key: Optional[str] = Field(None, max_length=255)


class PatientUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=10)
    first_name: Optional[str] = Field(None, max_length=50)
    last_name: Optional[str] = Field(None, max_length=50)
    date_of_birth: Optional[date] = None
    gender: Optional[Gender] = None
    blood_group: Optional[str] = Field(None, max_length=5)
    marital_status: Optional[str] = Field(None, max_length=20)
    occupation: Optional[str] = Field(None, max_length=100)
    company: Optional[str] = Field(None, max_length=100)
    contact_number: Optional[PhoneNumber] = Field(None, max_length=20)
    photo_s3_key: Optional[str] = Field(None, max_length=255)
    is_active: Optional[bool] = None


class PatientResponse(BaseModel):
    patient_id: UUID
    clinic_id: UUID
    title: Optional[str] = None
    first_name: str
    last_name: str
    date_of_birth: date
    gender: Gender
    blood_group: Optional[str] = None
    marital_status: Optional[str] = None
    occupation: Optional[str] = None
    company: Optional[str] = None
    contact_number: str
    photo_s3_key: Optional[str] = None
    is_active: bool
    created_by: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime
    version: int = 1
    server_updated_at: Optional[datetime] = None

    @computed_field
    @property
    def name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    model_config = ConfigDict(from_attributes=True, arbitrary_types_allowed=True)


# ══════════════════════════════════════════════════════════════════════════════
# 2. PATIENT CONTACT (1:1)
# ══════════════════════════════════════════════════════════════════════════════


class PatientContactCreate(BaseModel):
    contact_number: PhoneNumber = Field(..., max_length=20)
    alternate_contact_number: Optional[PhoneNumber] = Field(None, max_length=20)
    email: Optional[EmailStr] = Field(None, max_length=100)
    aadhar_number: AadharNumber
    abha_id: Optional[str] = Field(None, max_length=50)
    local_updated_at: Optional[datetime] = None
    sync_status: Optional[str] = Field(None, max_length=20)


class PatientContactUpdate(BaseModel):
    contact_number: Optional[PhoneNumber] = Field(None, max_length=20)
    alternate_contact_number: Optional[PhoneNumber] = Field(None, max_length=20)
    email: Optional[EmailStr] = Field(None, max_length=100)
    aadhar_number: Optional[AadharNumber] = None
    abha_id: Optional[str] = Field(None, max_length=50)
    local_updated_at: Optional[datetime] = None
    sync_status: Optional[str] = Field(None, max_length=20)


class PatientContactResponse(BaseModel):
    contact_id: UUID
    patient_id: UUID
    contact_number: str
    alternate_contact_number: Optional[str] = None
    email: Optional[str] = None
    aadhar_number: str
    abha_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    version: int = 1
    server_updated_at: Optional[datetime] = None
    local_updated_at: Optional[datetime] = None
    sync_status: Optional[str] = "synced"

    model_config = ConfigDict(from_attributes=True)


# ══════════════════════════════════════════════════════════════════════════════
# 3. PATIENT ADDRESS (1:1)
# ══════════════════════════════════════════════════════════════════════════════


class PatientAddressCreate(BaseModel):
    address_type: Optional[str] = Field("residential", max_length=20)
    address: str
    city: str = Field(..., max_length=50)
    state: str = Field(..., max_length=50)
    pincode: str = Field(..., max_length=10)
    is_primary: Optional[bool] = True
    sync_status: Optional[str] = Field(None, max_length=20)


class PatientAddressUpdate(BaseModel):
    address_type: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=50)
    state: Optional[str] = Field(None, max_length=50)
    pincode: Optional[str] = Field(None, max_length=10)
    is_primary: Optional[bool] = None
    sync_status: Optional[str] = Field(None, max_length=20)


class PatientAddressResponse(BaseModel):
    address_id: UUID
    patient_id: UUID
    address_type: Optional[str] = "residential"
    address: str
    city: str
    state: str
    pincode: str
    is_primary: bool = True
    created_at: datetime
    updated_at: datetime
    version: int = 1
    sync_status: Optional[str] = "synced"

    model_config = ConfigDict(from_attributes=True)


# ══════════════════════════════════════════════════════════════════════════════
# 4. EMERGENCY CONTACT (1:many)
# ══════════════════════════════════════════════════════════════════════════════


class EmergencyContactCreate(BaseModel):
    contact_priority: Optional[int] = 1
    name: str = Field(..., max_length=100)
    relationship: str = Field(..., max_length=20)
    contact_number: PhoneNumber = Field(..., max_length=20)
    alternate_number: Optional[PhoneNumber] = Field(None, max_length=20)
    email: Optional[EmailStr] = Field(None, max_length=100)
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=50)
    state: Optional[str] = Field(None, max_length=50)
    pincode: Optional[str] = Field(None, max_length=10)


class EmergencyContactUpdate(BaseModel):
    contact_priority: Optional[int] = None
    name: Optional[str] = Field(None, max_length=100)
    relationship: Optional[str] = Field(None, max_length=20)
    contact_number: Optional[PhoneNumber] = Field(None, max_length=20)
    alternate_number: Optional[PhoneNumber] = Field(None, max_length=20)
    email: Optional[EmailStr] = Field(None, max_length=100)
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=50)
    state: Optional[str] = Field(None, max_length=50)
    pincode: Optional[str] = Field(None, max_length=10)


class EmergencyContactResponse(BaseModel):
    emergency_contact_id: UUID
    patient_id: UUID
    contact_priority: int = 1
    name: str
    relationship: str = Field(..., validation_alias="relationship_")
    contact_number: str
    alternate_number: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    created_at: datetime
    version: int = 1
    sync_status: Optional[str] = "synced"

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


# ══════════════════════════════════════════════════════════════════════════════
# 5. ALLERGY (1:many)
# ══════════════════════════════════════════════════════════════════════════════


class AllergyCreate(BaseModel):
    allergen: str = Field(..., max_length=100)
    severity: AllergySeverity
    reaction: Optional[str] = Field(None, max_length=255)
    verified_date: Optional[date] = None
    notes: Optional[str] = None


class AllergyUpdate(BaseModel):
    allergen: Optional[str] = Field(None, max_length=100)
    severity: Optional[AllergySeverity] = None
    reaction: Optional[str] = Field(None, max_length=255)
    verified_date: Optional[date] = None
    notes: Optional[str] = None


class AllergyResponse(BaseModel):
    allergy_id: UUID
    patient_id: UUID
    allergen: str
    severity: AllergySeverity
    reaction: Optional[str] = None
    verified_date: Optional[date] = None
    notes: Optional[str] = None
    created_at: datetime
    created_by: Optional[UUID] = None

    model_config = ConfigDict(from_attributes=True)


# ══════════════════════════════════════════════════════════════════════════════
# 6. INSURANCE (1:1)
# ══════════════════════════════════════════════════════════════════════════════


class InsuranceCreate(BaseModel):
    provider: str = Field(..., max_length=100)
    policy_number: str = Field(..., max_length=50)
    policy_holder_name: Optional[str] = Field(None, max_length=100)
    policy_holder_relationship: Optional[str] = Field(None, max_length=20)
    policy_expiry_date: Optional[date] = None
    coverage_amount: Optional[Decimal] = None
    is_primary: Optional[bool] = True
    is_active: Optional[bool] = True


class InsuranceUpdate(BaseModel):
    provider: Optional[str] = Field(None, max_length=100)
    policy_number: Optional[str] = Field(None, max_length=50)
    policy_holder_name: Optional[str] = Field(None, max_length=100)
    policy_holder_relationship: Optional[str] = Field(None, max_length=20)
    policy_expiry_date: Optional[date] = None
    coverage_amount: Optional[Decimal] = None
    is_primary: Optional[bool] = None
    is_active: Optional[bool] = None


class InsuranceResponse(BaseModel):
    insurance_id: UUID
    patient_id: UUID
    provider: str
    policy_number: str
    policy_holder_name: Optional[str] = None
    policy_holder_relationship: Optional[str] = None
    policy_expiry_date: Optional[date] = None
    coverage_amount: Optional[Decimal] = None
    is_primary: bool = True
    is_active: bool = True
    created_at: datetime
    version: int = 1
    sync_status: Optional[str] = "synced"

    model_config = ConfigDict(from_attributes=True)


# ══════════════════════════════════════════════════════════════════════════════
# 6. MEDICAL PROFILE (1:1)
# ══════════════════════════════════════════════════════════════════════════════


class MedicalProfileCreate(BaseModel):
    medical_conditions: Optional[Any] = None
    current_medications: Optional[str] = None
    previous_surgeries: Optional[str] = None
    medical_history_notes: Optional[str] = None
    lifestyle_options: Optional[Any] = None


class MedicalProfileUpdate(BaseModel):
    medical_conditions: Optional[Any] = None
    current_medications: Optional[str] = None
    previous_surgeries: Optional[str] = None
    medical_history_notes: Optional[str] = None
    lifestyle_options: Optional[Any] = None


class MedicalProfileResponse(BaseModel):
    medical_profile_id: UUID
    patient_id: UUID
    medical_conditions: Optional[Any] = None
    current_medications: Optional[str] = None
    previous_surgeries: Optional[str] = None
    medical_history_notes: Optional[str] = None
    lifestyle_options: Optional[Any] = None

    model_config = ConfigDict(from_attributes=True)


# ══════════════════════════════════════════════════════════════════════════════
# 7. PATIENT PREFERENCES (1:1)
# ══════════════════════════════════════════════════════════════════════════════


class PatientPreferencesCreate(BaseModel):
    appointment_confirmations: bool = True
    appointment_reminders: bool = True
    prescription_ready: bool = True
    payment_received: bool = False
    payment_reminders: bool = True
    system_updates: bool = False
    email_frequency: Optional[str] = Field(None, max_length=20)
    quiet_hours: Optional[str] = Field(None, max_length=50)


class PatientPreferencesUpdate(BaseModel):
    appointment_confirmations: Optional[bool] = None
    appointment_reminders: Optional[bool] = None
    prescription_ready: Optional[bool] = None
    payment_received: Optional[bool] = None
    payment_reminders: Optional[bool] = None
    system_updates: Optional[bool] = None
    email_frequency: Optional[str] = Field(None, max_length=20)
    quiet_hours: Optional[str] = Field(None, max_length=50)


class PatientPreferencesResponse(BaseModel):
    preference_id: UUID
    patient_id: UUID
    appointment_confirmations: bool
    appointment_reminders: bool
    prescription_ready: bool
    payment_received: bool
    payment_reminders: bool
    system_updates: bool
    email_frequency: Optional[str] = None
    quiet_hours: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# ══════════════════════════════════════════════════════════════════════════════
# 8. PATIENT MEDIA (1:1)
# ══════════════════════════════════════════════════════════════════════════════


class PatientMediaCreate(BaseModel):
    photo_s3_key: Optional[str] = Field(None, max_length=255)
    uploaded_at: Optional[datetime] = None


class PatientMediaUpdate(BaseModel):
    photo_s3_key: Optional[str] = Field(None, max_length=255)
    uploaded_at: Optional[datetime] = None


class PatientMediaResponse(BaseModel):
    media_id: UUID
    patient_id: UUID
    photo_s3_key: Optional[str] = None
    uploaded_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# ══════════════════════════════════════════════════════════════════════════════
# FLATTENED SCHEMAS (single-endpoint API)
# ══════════════════════════════════════════════════════════════════════════════


class PatientFullCreate(BaseModel):
    # Core (required)
    clinic_id: UUID
    first_name: str = Field(..., max_length=50)
    last_name: str = Field(..., max_length=50)
    date_of_birth: date
    gender: Gender
    contact_number: PhoneNumber = Field(..., max_length=20)
    # Core (optional)
    title: Optional[str] = Field(None, max_length=10)
    blood_group: Optional[str] = Field(None, max_length=5)
    marital_status: Optional[str] = Field(None, max_length=20)
    occupation: Optional[str] = Field(None, max_length=100)
    company: Optional[str] = Field(None, max_length=100)
    photo_s3_key: Optional[str] = Field(None, max_length=255)

    # Nested (all optional)
    contact: Optional[PatientContactCreate] = None
    address: Optional[PatientAddressCreate] = None
    emergency_contacts: Optional[list[EmergencyContactCreate]] = None
    allergies: Optional[list[AllergyCreate]] = None
    insurance: Optional[InsuranceCreate] = None
    medical_profile: Optional[MedicalProfileCreate] = None
    preferences: Optional[PatientPreferencesCreate] = None
    media: Optional[PatientMediaCreate] = None

    @model_validator(mode="after")
    def emergency_contact_differs_from_primary(self):
        if not self.contact or not self.emergency_contacts:
            return self
        primary = self.contact.contact_number
        for i, ec in enumerate(self.emergency_contacts):
            if ec.contact_number == primary:
                raise ValueError(
                    f"Emergency contact #{i + 1} phone number cannot be the same as the primary contact number"
                )
        return self


class PatientFullUpdate(BaseModel):
    # Core (all optional)
    title: Optional[str] = Field(None, max_length=10)
    first_name: Optional[str] = Field(None, max_length=50)
    last_name: Optional[str] = Field(None, max_length=50)
    date_of_birth: Optional[date] = None
    gender: Optional[Gender] = None
    blood_group: Optional[str] = Field(None, max_length=5)
    marital_status: Optional[str] = Field(None, max_length=20)
    occupation: Optional[str] = Field(None, max_length=100)
    company: Optional[str] = Field(None, max_length=100)
    contact_number: Optional[PhoneNumber] = Field(None, max_length=20)
    photo_s3_key: Optional[str] = Field(None, max_length=255)
    is_active: Optional[bool] = None

    # Nested (all optional, only upserted if provided)
    contact: Optional[PatientContactCreate] = None
    address: Optional[PatientAddressCreate] = None
    emergency_contacts: Optional[list[EmergencyContactCreate]] = None
    allergies: Optional[list[AllergyCreate]] = None
    insurance: Optional[InsuranceCreate] = None
    medical_profile: Optional[MedicalProfileCreate] = None
    preferences: Optional[PatientPreferencesCreate] = None
    media: Optional[PatientMediaCreate] = None

    @model_validator(mode="after")
    def emergency_contact_differs_from_primary(self):
        if not self.contact or not self.emergency_contacts:
            return self
        primary = self.contact.contact_number
        for i, ec in enumerate(self.emergency_contacts):
            if ec.contact_number == primary:
                raise ValueError(
                    f"Emergency contact #{i + 1} phone number cannot be the same as the primary contact number"
                )
        return self


# ══════════════════════════════════════════════════════════════════════════════
# TABLE-BASED PATCH UPDATE SCHEMA (for normalized DB updates)
# ══════════════════════════════════════════════════════════════════════════════


class PatientTableUpdate(BaseModel):
    """Partial update for patients table fields only"""

    title: Optional[str] = Field(None, max_length=10)
    first_name: Optional[str] = Field(None, max_length=50)
    last_name: Optional[str] = Field(None, max_length=50)
    date_of_birth: Optional[date] = None
    gender: Optional[Gender] = None
    blood_group: Optional[str] = Field(None, max_length=5)
    marital_status: Optional[str] = Field(None, max_length=20)
    occupation: Optional[str] = Field(None, max_length=100)
    company: Optional[str] = Field(None, max_length=100)
    contact_number: Optional[PhoneNumber] = Field(None, max_length=20)
    photo_s3_key: Optional[str] = Field(None, max_length=255)
    is_active: Optional[bool] = None


class PatientPatchUpdate(BaseModel):
    """Table-based PATCH update matching database structure"""

    patients: Optional[PatientTableUpdate] = None
    patient_contacts: Optional[PatientContactUpdate] = None
    patient_addresses: Optional[PatientAddressUpdate] = None
    insurance: Optional[InsuranceUpdate] = None
    medical_profiles: Optional[MedicalProfileUpdate] = None
    patient_preferences: Optional[PatientPreferencesUpdate] = None
    emergency_contacts: Optional[list[EmergencyContactCreate]] = None
    allergies: Optional[list[AllergyCreate]] = None
    patient_media: Optional[PatientMediaUpdate] = None


class PatientFullResponse(BaseModel):
    patient_id: UUID
    clinic_id: UUID
    title: Optional[str] = None
    first_name: str
    last_name: str
    date_of_birth: date
    gender: Gender
    blood_group: Optional[str] = None
    marital_status: Optional[str] = None
    occupation: Optional[str] = None
    company: Optional[str] = None
    contact_number: str
    photo_s3_key: Optional[str] = None
    is_active: bool
    created_by: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime
    version: int = 1
    server_updated_at: Optional[datetime] = None

    @computed_field
    @property
    def name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    # Nested (None if not yet created)
    contact: Optional[PatientContactResponse] = None
    address: Optional[PatientAddressResponse] = None
    emergency_contacts: list[EmergencyContactResponse] = []
    allergies: list[AllergyResponse] = []
    insurance: Optional[InsuranceResponse] = None
    medical_profile: Optional[MedicalProfileResponse] = None
    preferences: Optional[PatientPreferencesResponse] = None
    media: Optional[PatientMediaResponse] = None

    model_config = ConfigDict(from_attributes=True)


# ══════════════════════════════════════════════════════════════════════════════
# 10. VISIT (1:many with Patient)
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
# 11. VITALS (1:1 with Visit)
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
