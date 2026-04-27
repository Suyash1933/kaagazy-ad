"""SQLAlchemy ORM models for Drug_Master, Prescription, and Medication."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship

from app.core.db import Base
from app.modules.prescription.schemas import PrescriptionStatus


class DrugMaster(Base):
    __tablename__ = "drug_master"

    drug_id    = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    drug_name  = Column(String(200), nullable=False, index=True)   # brand / trade name
    generic_name = Column(String(200), nullable=False, index=True)
    drug_type  = Column(String(20),  nullable=False)               # tablet/capsule/liquid/injection/topical
    manufacturer = Column(String(200), nullable=True)
    strength   = Column(String(50),  nullable=False)               # e.g. "500mg", "5mg/5ml"
    unit       = Column(String(20),  nullable=True)                # e.g. "mg", "ml"
    is_controlled_substance = Column(Boolean, default=False, nullable=False)
    clinic_id  = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("clinics.clinic_id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    is_active  = Column(Boolean, default=True, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    medications = relationship("Medication", back_populates="drug")


class Prescription(Base):
    __tablename__ = "prescriptions"

    prescription_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    visit_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("visits.visit_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    prescribed_by = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.user_id"),
        nullable=False,
    )
    prescribed_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    status = Column(
        SAEnum(
            PrescriptionStatus,
            native_enum=False,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
        default=PrescriptionStatus.DRAFT.value,
    )
    valid_until = Column(Date, nullable=True)
    pdf_s3_key = Column(String(255), nullable=True)
    warnings_flagged = Column(Boolean, default=False, nullable=False)
    warning_details = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    observation = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    medications = relationship("Medication", back_populates="prescription", cascade="all, delete-orphan")


class Medication(Base):
    __tablename__ = "medications"

    medication_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    prescription_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("prescriptions.prescription_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    drug_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("drug_master.drug_id"),
        nullable=True,
    )
    name = Column(String(100), nullable=False)
    dosage = Column(String(50), nullable=False)
    frequency = Column(String(50), nullable=False)
    route = Column(String(50), nullable=True)
    duration = Column(String(50), nullable=True)
    quantity = Column(Integer, nullable=True)
    refills_allowed = Column(Integer, default=0, nullable=False)
    instructions = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    prescription = relationship("Prescription", back_populates="medications")
    drug = relationship("DrugMaster", back_populates="medications")
