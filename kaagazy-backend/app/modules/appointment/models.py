"""SQLAlchemy ORM models for Appointments, Slots, and Waitlist."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship

from app.core.db import Base


class AppointmentSlot(Base):
    """
    A time slot block tied to a doctor on a specific day.
    capacity=1 for normal slots; higher for group sessions.
    booked_count is incremented atomically when an appointment is created.
    """

    __tablename__ = "appointment_slots"

    slot_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    doctor_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("doctors.doctor_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    clinic_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("clinics.clinic_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    start_time = Column(DateTime(timezone=True), nullable=False, index=True)
    end_time = Column(DateTime(timezone=True), nullable=False)

    capacity = Column(Integer, nullable=False, default=1)
    booked_count = Column(Integer, nullable=False, default=0)

    is_blocked = Column(Boolean, nullable=False, default=False)  # manually blocked by admin

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    appointments = relationship("Appointment", back_populates="slot")
    waitlist_entries = relationship("WaitlistEntry", back_populates="slot")


class Appointment(Base):
    """
    Core appointment record linking Patient + Slot + Doctor.

    Status workflow:
        scheduled → confirmed → in_progress → completed
                                           ↘ cancelled
                             → no_show (requires confirmed first)
        Any status → cancelled (with cancellation_reason)

    Rescheduling: creates a new Appointment, sets old one to cancelled
    with cancellation_reason="rescheduled" and links via rescheduled_to_id.
    """

    __tablename__ = "appointments"

    appointment_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    clinic_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("clinics.clinic_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    patient_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("patients.patient_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    doctor_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("doctors.doctor_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    slot_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("appointment_slots.slot_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    status = Column(
        SAEnum(
            "scheduled", "confirmed", "in_progress", "completed", "cancelled", "no_show",
            name="appt_status", create_constraint=True, native_enum=False,
        ),
        nullable=False,
        default="scheduled",
        index=True,
    )

    notes = Column(Text, nullable=True)

    # Cancellation
    cancellation_reason = Column(Text, nullable=True)
    cancelled_at = Column(DateTime(timezone=True), nullable=True)
    cancelled_by = Column(PG_UUID(as_uuid=True), nullable=True)

    # Rescheduling history: old appointment points to new
    rescheduled_to_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("appointments.appointment_id", ondelete="SET NULL"),
        nullable=True,
    )

    # Check-in
    arrived_at = Column(DateTime(timezone=True), nullable=True)

    # Linked visit after completion
    visit_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("visits.visit_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    booked_by = Column(PG_UUID(as_uuid=True), nullable=True)  # user_id of receptionist/admin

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

    slot = relationship("AppointmentSlot", back_populates="appointments")
    patient = relationship("Patient", foreign_keys=[patient_id])
    doctor = relationship("Doctor", foreign_keys=[doctor_id])


class WaitlistEntry(Base):
    """
    Auto-created when a slot is at capacity.
    position is 1-indexed within the slot's waitlist.
    """

    __tablename__ = "waitlist_entries"

    waitlist_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    clinic_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("clinics.clinic_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    slot_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("appointment_slots.slot_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    patient_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("patients.patient_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    doctor_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("doctors.doctor_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    position = Column(Integer, nullable=False, default=1)
    notes = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)

    added_by = Column(PG_UUID(as_uuid=True), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    slot = relationship("AppointmentSlot", back_populates="waitlist_entries")
