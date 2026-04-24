from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Time
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship

from app.core.db import Base


class Doctor(Base):
    __tablename__ = "doctors"

    doctor_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    clinic_id = Column(PG_UUID(as_uuid=True), nullable=False, index=True)
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=True)

    name = Column(String(100), nullable=False, index=True)
    specialization = Column(String(100), nullable=False, index=True)
    department = Column(String(100), nullable=False, index=True)
    registration_number = Column(String(50), nullable=True)  # MCI

    qualifications = Column(String(200), nullable=True)
    experience_years = Column(Integer, nullable=True)
    consultation_fee = Column(Integer, nullable=True)  # INR
    room_location = Column(String(100), nullable=True)
    phone = Column(String(20), nullable=True)
    email = Column(String(100), nullable=True)

    # "Present" | "Break" | "On Leave" | "Absent" | "Not Available"
    status = Column(String(20), nullable=False, default="Present")
    is_active = Column(Boolean, default=True, nullable=False)

    created_by = Column(PG_UUID(as_uuid=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    deleted_by = Column(PG_UUID(as_uuid=True), nullable=True)

    availability_schedules = relationship(
        "DoctorAvailabilitySchedule", back_populates="doctor", cascade="all, delete-orphan"
    )


class DoctorAvailabilitySchedule(Base):
    __tablename__ = "doctor_availability_schedules"

    schedule_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    doctor_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("doctors.doctor_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    day_of_week = Column(Integer, nullable=False)  # 0=Monday, 6=Sunday
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    slot_duration_minutes = Column(Integer, nullable=False, default=15)
    is_active = Column(Boolean, default=True)

    doctor = relationship("Doctor", back_populates="availability_schedules")