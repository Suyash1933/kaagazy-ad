"""SQLAlchemy ORM models for Visit and Vitals.

PR-1: Module skeleton — defines the visits and vitals tables.
Tables are created via Base.metadata.create_all() on application startup.
No Alembic migration required for the initial table creation.

Design notes:
- Enums stored as VARCHAR (native_enum=False) — consistent with User.role pattern.
- finalized_by has a separate FK to users.user_id from doctor_id; no SA relationship
  is defined for these FKs to avoid ambiguous-join errors.
- bmi is a plain nullable column; value is computed in Python before insert/update.
"""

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
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship

from app.core.db import Base
from app.modules.visit.schemas import HeightUnit, TemperatureUnit, VisitStatus, VisitType, WeightUnit


class Visit(Base):
    __tablename__ = "visits"

    visit_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    patient_id = Column(
        PG_UUID(as_uuid=True),
        # PR-A7: RESTRICT — cannot delete a patient who has visits.
        # NOTE: ON DELETE NO ACTION (the previous default) is functionally
        # identical for non-deferrable constraints in PostgreSQL.  The migration
        # in _apply_migrations() makes this explicit for new deployments.
        ForeignKey("patients.patient_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    doctor_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.user_id"),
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

    # PR-9: encounter type (OPD / IPD / Emergency / Follow-up / Teleconsult)
    visit_type = Column(
        SAEnum(
            VisitType,
            native_enum=False,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=True,
    )

    # SOAP fields — all optional at DB level; presence enforced in service layer
    chief_complaint = Column(Text, nullable=True)
    # PR-9: S — Subjective (patient-reported symptoms, HPI)
    subjective = Column(Text, nullable=True)
    # PR-9: O — Objective (clinician observations, physical exam)
    objective = Column(Text, nullable=True)
    history_present_illness = Column(Text, nullable=True)
    physical_examination = Column(Text, nullable=True)
    assessment = Column(Text, nullable=True)
    plan = Column(Text, nullable=True)
    note_soap = Column(Text, nullable=True)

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

    # ── PR-8: Offline sync fields (all nullable — safe ADD COLUMN on live table) ──
    # Added via _apply_migrations() in main.py so existing rows get NULL defaults.
    # sync_version is seeded to 1 on new rows via server_default.
    sync_version = Column(Integer, nullable=True)
    sync_status = Column(String(20), nullable=True)   # e.g. "pending", "synced"
    device_id = Column(PG_UUID(as_uuid=True), nullable=True)
    last_synced_at = Column(DateTime(timezone=True), nullable=True)


class Vitals(Base):
    __tablename__ = "vitals"

    vital_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    visit_id = Column(
        PG_UUID(as_uuid=True),
        # PR-A7: CASCADE — deleting a visit also deletes its vitals record.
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
    # Computed by Python before insert/update; not a PostgreSQL GENERATED column
    # to avoid complexity with unit conversions across kg/lbs and cm/inches.
    bmi = Column(Numeric(4, 1), nullable=True)

    recorded_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    recorded_by = Column(
        PG_UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=True
    )
    notes = Column(Text, nullable=True)

    visit = relationship("Visit", back_populates="vitals")
