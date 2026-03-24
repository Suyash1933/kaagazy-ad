from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Enum as SQLEnum,
)
from sqlalchemy.dialects.postgresql import JSON, UUID as PG_UUID
from sqlalchemy.orm import relationship

from app.core.db import Base
from app.modules.patient.schemas import AllergyReactionType, AllergySeverity, Gender


# ── 1. Patient (core) ──────────────────────────────────────────────────────────


class Patient(Base):
    __tablename__ = "patients"

    __table_args__ = (
        UniqueConstraint("clinic_id", "patient_no", name="uq_patients_clinic_patient_no"),
    )

    patient_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    patient_no = Column(BigInteger, nullable=True)
    clinic_id = Column(
        PG_UUID(as_uuid=True), nullable=False, index=True
    )  # FK to clinics.id - will be added when clinics module exists

    title = Column(String(10), nullable=True)
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)

    date_of_birth = Column(Date, nullable=False)
    gender = Column(SQLEnum(Gender, name="gender_enum"), nullable=False)
    blood_group = Column(String(5), nullable=True)

    marital_status = Column(String(20), nullable=True)
    occupation = Column(String(100), nullable=True)
    company = Column(String(100), nullable=True)

    contact_number = Column(String(20), nullable=False, index=True)
    photo_s3_key = Column(String(255), nullable=True)

    is_active = Column(Boolean, default=True)
    created_by = Column(
        PG_UUID(as_uuid=True), nullable=True
    )  # FK to users.id - will be added when users module exists

    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    version = Column(Integer, default=1, nullable=False)
    server_updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # relationships
    contact = relationship("PatientContact", back_populates="patient", uselist=False)
    address = relationship("PatientAddress", back_populates="patient", uselist=False)
    emergency_contacts = relationship("EmergencyContact", back_populates="patient")
    allergies = relationship("Allergy", back_populates="patient")
    insurance = relationship("Insurance", back_populates="patient", uselist=False)
    medical_profile = relationship(
        "MedicalProfile", back_populates="patient", uselist=False
    )
    preferences = relationship(
        "PatientPreferences", back_populates="patient", uselist=False
    )
    media = relationship("PatientMedia", back_populates="patient", uselist=False)


# ── 2. Patient Contact (1:1) ───────────────────────────────────────────────────


class PatientContact(Base):
    __tablename__ = "patient_contacts"

    contact_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    patient_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("patients.patient_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    contact_number = Column(String(20), nullable=False, index=True)
    alternate_contact_number = Column(String(20), nullable=True)
    email = Column(String(100), nullable=True)
    aadhar_number = Column(String(12), nullable=False, unique=True)
    abha_id = Column(String(50), nullable=True)

    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    version = Column(Integer, default=1, nullable=False)
    server_updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    local_updated_at = Column(DateTime(timezone=True), nullable=True)
    sync_status = Column(String(20), default="synced")

    patient = relationship("Patient", back_populates="contact")


# ── 3. Patient Address (1:1) ───────────────────────────────────────────────────


class PatientAddress(Base):
    __tablename__ = "patient_addresses"

    address_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    patient_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("patients.patient_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    address_type = Column(String(20), default="residential")
    address = Column(Text, nullable=False)
    city = Column(String(50), nullable=False)
    state = Column(String(50), nullable=False)
    pincode = Column(String(10), nullable=False)
    is_primary = Column(Boolean, default=True)

    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    version = Column(Integer, default=1, nullable=False)
    sync_status = Column(String(20), default="synced")

    patient = relationship("Patient", back_populates="address")


# ── 4. Emergency Contact (1:many) ──────────────────────────────────────────────


class EmergencyContact(Base):
    __tablename__ = "emergency_contacts"

    emergency_contact_id = Column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid4
    )
    patient_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("patients.patient_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    contact_priority = Column(Integer, default=1)
    name = Column(String(100), nullable=False)
    relationship_ = Column("relationship", String(20), nullable=False)
    contact_number = Column(String(20), nullable=False)
    alternate_number = Column(String(20), nullable=True)
    email = Column(String(100), nullable=True)
    address = Column(Text, nullable=True)
    city = Column(String(50), nullable=True)
    state = Column(String(50), nullable=True)
    pincode = Column(String(10), nullable=True)

    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    version = Column(Integer, default=1, nullable=False)
    sync_status = Column(String(20), default="synced")

    patient = relationship("Patient", back_populates="emergency_contacts")


# ── 5. Allergy (1:many) ───────────────────────────────────────────────────────


class Allergy(Base):
    __tablename__ = "allergies"

    allergy_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    patient_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("patients.patient_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    allergen = Column(String(100), nullable=False)
    reaction_type = Column(
        SQLEnum(AllergyReactionType, name="allergy_reaction_type_enum", native_enum=False),
        nullable=True,
    )
    reaction = Column(String(255), nullable=True)
    severity = Column(
        SQLEnum(AllergySeverity, name="allergy_severity_enum", native_enum=False),
        nullable=False,
    )
    verified_date = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    created_by = Column(PG_UUID(as_uuid=True), nullable=True)

    patient = relationship("Patient", back_populates="allergies")


# ── 6. Insurance (1:1) ─────────────────────────────────────────────────────────


class Insurance(Base):
    __tablename__ = "insurance"

    insurance_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    patient_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("patients.patient_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    provider = Column(String(100), nullable=False)
    policy_number = Column(String(50), nullable=False)
    policy_holder_name = Column(String(100), nullable=True)
    policy_holder_relationship = Column(String(20), nullable=True)
    policy_expiry_date = Column(Date, nullable=True)
    coverage_amount = Column(Numeric(12, 2), nullable=True)
    is_primary = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)

    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    version = Column(Integer, default=1, nullable=False)
    sync_status = Column(String(20), default="synced")

    patient = relationship("Patient", back_populates="insurance")


# ── 6. Medical Profile (1:1) ───────────────────────────────────────────────────


class MedicalProfile(Base):
    __tablename__ = "medical_profiles"

    medical_profile_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    patient_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("patients.patient_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    medical_conditions = Column(JSON, nullable=True)
    current_medications = Column(Text, nullable=True)
    previous_surgeries = Column(Text, nullable=True)
    medical_history_notes = Column(Text, nullable=True)
    lifestyle_options = Column(JSON, nullable=True)

    patient = relationship("Patient", back_populates="medical_profile")


# ── 7. Patient Preferences (1:1) ───────────────────────────────────────────────


class PatientPreferences(Base):
    __tablename__ = "patient_preferences"

    preference_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    patient_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("patients.patient_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    appointment_confirmations = Column(Boolean, default=True)
    appointment_reminders = Column(Boolean, default=True)
    prescription_ready = Column(Boolean, default=True)
    payment_received = Column(Boolean, default=False)
    payment_reminders = Column(Boolean, default=True)
    system_updates = Column(Boolean, default=False)
    email_frequency = Column(String(20), nullable=True)
    quiet_hours = Column(String(50), nullable=True)

    patient = relationship("Patient", back_populates="preferences")


# ── 8. Patient Media (1:1) ─────────────────────────────────────────────────────


class PatientMedia(Base):
    __tablename__ = "patient_media"

    media_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    patient_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("patients.patient_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    photo_s3_key = Column(String(255), nullable=True)
    uploaded_at = Column(DateTime(timezone=True), nullable=True)

    patient = relationship("Patient", back_populates="media")
