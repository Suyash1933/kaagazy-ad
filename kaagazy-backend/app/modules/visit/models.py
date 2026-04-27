"""SQLAlchemy ORM models for Visit and Vitals."""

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
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID as PG_UUID
from sqlalchemy.orm import relationship

from app.core.db import Base
from app.modules.visit.schemas import HeightUnit, TemperatureUnit, VisitStatus, VisitType, WeightUnit


class Visit(Base):
    __tablename__ = "visits"

    visit_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    patient_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("patients.patient_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    doctor_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("doctors.doctor_id"),
        nullable=False,
        index=True,
    )
    visit_date = Column(DateTime(timezone=True), nullable=False, index=True)
    status = Column(
        SAEnum(
            VisitStatus,
            native_enum=False,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
        default=VisitStatus.DRAFT.value,
    )

    visit_type = Column(
        SAEnum(
            VisitType,
            native_enum=False,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=True,
    )

    chief_complaint = Column(Text, nullable=True)
    subjective = Column(Text, nullable=True)
    objective = Column(Text, nullable=True)
    history_present_illness = Column(Text, nullable=True)
    physical_examination = Column(Text, nullable=True)
    assessment = Column(Text, nullable=True)
    plan = Column(Text, nullable=True)
    note_soap = Column(Text, nullable=True)

    notes = Column(Text, nullable=True)
    lab_tests = Column(ARRAY(Text), nullable=True)
    advice = Column(Text, nullable=True)
    ai_generated = Column(Boolean, default=False, nullable=False)
    follow_up_date = Column(Date, nullable=True)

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
    finalized_at = Column(DateTime(timezone=True), nullable=True)
    # Separate FK to users — no SA relationship to avoid ambiguous join with doctor_id
    finalized_by = Column(
        PG_UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=True
    )

    vitals = relationship("Vitals", back_populates="visit", uselist=False)

    sync_version = Column(Integer, nullable=True)
    sync_status = Column(String(20), nullable=True)
    device_id = Column(PG_UUID(as_uuid=True), nullable=True)
    last_synced_at = Column(DateTime(timezone=True), nullable=True)


class Vitals(Base):
    __tablename__ = "vitals"

    vital_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    visit_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("visits.visit_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    blood_pressure_systolic = Column(Integer, nullable=True)
    blood_pressure_diastolic = Column(Integer, nullable=True)
    heart_rate = Column(Integer, nullable=True)
    respiratory_rate = Column(Integer, nullable=True)
    temperature = Column(Numeric(4, 1), nullable=True)
    temperature_unit = Column(
        SAEnum(
            TemperatureUnit,
            native_enum=False,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=True,
    )
    oxygen_saturation = Column(Integer, nullable=True)
    weight = Column(Numeric(5, 2), nullable=True)
    weight_unit = Column(
        SAEnum(
            WeightUnit,
            native_enum=False,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=True,
    )
    height = Column(Numeric(5, 2), nullable=True)
    height_unit = Column(
        SAEnum(
            HeightUnit,
            native_enum=False,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=True,
    )
    bmi = Column(Numeric(4, 1), nullable=True)  # computed in Python before insert/update
    blood_sugar = Column(Numeric(6, 1), nullable=True)

    recorded_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    recorded_by = Column(
        PG_UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=True
    )

    visit = relationship("Visit", back_populates="vitals")
