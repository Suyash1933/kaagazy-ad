"""Appointment repository — all database access for Appointment, Slot, and Waitlist models.

Audit logging is NOT performed here.  Every caller that mutates data must:
  1. Call the service/repository with commit=False
  2. Write an audit log entry via write_audit_log_inline(db, ...)
  3. Call db.commit()

This pattern guarantees that no write is ever committed without an audit record.
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.modules.appointment.models import Appointment, AppointmentSlot, WaitlistEntry
from app.modules.appointment.schemas import AppointmentStatus, SlotCreate


class AppointmentRepository:

    # ── Slots ──────────────────────────────────────────────────────────────────

    def create_slot(
        self,
        db: Session,
        data: SlotCreate,
        clinic_id: UUID,
        commit: bool = False,
    ) -> AppointmentSlot:
        slot = AppointmentSlot(
            doctor_id=data.doctor_id,
            clinic_id=clinic_id,
            start_time=data.start_time,
            end_time=data.end_time,
            capacity=data.capacity,
        )
        db.add(slot)
        if commit:
            db.commit()
            db.refresh(slot)
        else:
            db.flush()
        return slot

    def get_slot_by_id(
        self,
        db: Session,
        slot_id: UUID,
        clinic_id: UUID,
        for_update: bool = False,
    ) -> Optional[AppointmentSlot]:
        """Fetch a slot by ID scoped to clinic. Always enforces tenant isolation."""
        q = db.query(AppointmentSlot).filter(
            AppointmentSlot.slot_id == slot_id,
            AppointmentSlot.clinic_id == clinic_id,
        )
        if for_update:
            q = q.with_for_update()
        return q.first()

    def slot_exists(self, db: Session, doctor_id: UUID, start_time: datetime, clinic_id: UUID) -> bool:
        return (
            db.query(AppointmentSlot)
            .filter(
                AppointmentSlot.doctor_id == doctor_id,
                AppointmentSlot.start_time == start_time,
                AppointmentSlot.clinic_id == clinic_id,
            )
            .first()
            is not None
        )

    def increment_booked_count(self, db: Session, slot_id: UUID, clinic_id: UUID) -> bool:
        """Atomically increment booked_count only if slot has capacity and is not blocked.
        Returns True if incremented, False if slot is full or blocked."""
        rows = db.query(AppointmentSlot).filter(
            AppointmentSlot.slot_id == slot_id,
            AppointmentSlot.clinic_id == clinic_id,
            AppointmentSlot.booked_count < AppointmentSlot.capacity,
            AppointmentSlot.is_blocked.is_(False),
        ).update({AppointmentSlot.booked_count: AppointmentSlot.booked_count + 1})
        return rows > 0

    def decrement_booked_count(self, db: Session, slot_id: UUID, clinic_id: UUID) -> None:
        db.query(AppointmentSlot).filter(
            AppointmentSlot.slot_id == slot_id,
            AppointmentSlot.clinic_id == clinic_id,
            AppointmentSlot.booked_count > 0,
        ).update({AppointmentSlot.booked_count: AppointmentSlot.booked_count - 1})

    def list_slots(
        self,
        db: Session,
        clinic_id: UUID,
        doctor_id: Optional[UUID] = None,
        date: Optional[datetime] = None,
        available_only: bool = False,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> List[AppointmentSlot]:
        q = db.query(AppointmentSlot).filter(AppointmentSlot.clinic_id == clinic_id)
        if doctor_id:
            q = q.filter(AppointmentSlot.doctor_id == doctor_id)
        if date:
            q = q.filter(func.date(AppointmentSlot.start_time) == date.date())
        if start_date:
            q = q.filter(AppointmentSlot.start_time >= start_date)
        if end_date:
            q = q.filter(AppointmentSlot.start_time <= end_date)
        if available_only:
            q = q.filter(
                AppointmentSlot.is_blocked.is_(False),
                AppointmentSlot.booked_count < AppointmentSlot.capacity,
            )
        return q.order_by(AppointmentSlot.start_time).all()

    # ── Appointments ──────────────────────────────────────────────────────────

    def create_appointment(
        self,
        db: Session,
        *,
        clinic_id: UUID,
        patient_id: UUID,
        doctor_id: UUID,
        slot_id: UUID,
        notes: Optional[str],
        status: AppointmentStatus,
        booked_by: UUID,
        commit: bool = False,
    ) -> Appointment:
        appt = Appointment(
            clinic_id=clinic_id,
            patient_id=patient_id,
            doctor_id=doctor_id,
            slot_id=slot_id,
            notes=notes,
            status=status,
            booked_by=booked_by,
        )
        db.add(appt)
        if commit:
            db.commit()
            db.refresh(appt)
        else:
            db.flush()
        return appt

    def get_appointment_by_id(
        self,
        db: Session,
        appointment_id: UUID,
        clinic_id: UUID,
    ) -> Optional[Appointment]:
        """Fetch an appointment by ID scoped to clinic. Always enforces tenant isolation."""
        return (
            db.query(Appointment)
            .filter(
                Appointment.appointment_id == appointment_id,
                Appointment.clinic_id == clinic_id,
            )
            .first()
        )

    def list_appointments(
        self,
        db: Session,
        clinic_id: UUID,
        doctor_id: Optional[UUID] = None,
        date: Optional[datetime] = None,
        patient_id: Optional[UUID] = None,
        statuses: Optional[List[str]] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> List[Appointment]:
        q = (
            db.query(Appointment)
            .filter(Appointment.clinic_id == clinic_id)
            .join(AppointmentSlot, Appointment.slot_id == AppointmentSlot.slot_id)
        )
        if doctor_id:
            q = q.filter(Appointment.doctor_id == doctor_id)
        if patient_id:
            q = q.filter(Appointment.patient_id == patient_id)
        if date:
            q = q.filter(func.date(AppointmentSlot.start_time) == date.date())
        if start_date:
            q = q.filter(AppointmentSlot.start_time >= start_date)
        if end_date:
            q = q.filter(AppointmentSlot.start_time <= end_date)
        if statuses:
            q = q.filter(Appointment.status.in_(statuses))
        return q.order_by(AppointmentSlot.start_time).all()

    # ── Waitlist ──────────────────────────────────────────────────────────────

    def get_active_waitlist_entry(
        self, db: Session, slot_id: UUID, patient_id: UUID, clinic_id: UUID
    ) -> Optional[WaitlistEntry]:
        return (
            db.query(WaitlistEntry)
            .filter(
                WaitlistEntry.slot_id == slot_id,
                WaitlistEntry.patient_id == patient_id,
                WaitlistEntry.clinic_id == clinic_id,
                WaitlistEntry.is_active.is_(True),
            )
            .first()
        )

    def get_max_waitlist_position(self, db: Session, slot_id: UUID, clinic_id: UUID) -> int:
        return (
            db.query(func.max(WaitlistEntry.position))
            .filter(
                WaitlistEntry.slot_id == slot_id,
                WaitlistEntry.clinic_id == clinic_id,
                WaitlistEntry.is_active.is_(True),
            )
            .scalar()
        ) or 0

    def create_waitlist_entry(
        self,
        db: Session,
        *,
        clinic_id: UUID,
        slot_id: UUID,
        patient_id: UUID,
        doctor_id: UUID,
        position: int,
        notes: Optional[str],
        added_by: UUID,
        commit: bool = False,
    ) -> WaitlistEntry:
        entry = WaitlistEntry(
            clinic_id=clinic_id,
            slot_id=slot_id,
            patient_id=patient_id,
            doctor_id=doctor_id,
            position=position,
            notes=notes,
            added_by=added_by,
        )
        db.add(entry)
        if commit:
            db.commit()
            db.refresh(entry)
        else:
            db.flush()
        return entry

    def get_next_waitlist_entry(self, db: Session, slot_id: UUID) -> Optional[WaitlistEntry]:
        return (
            db.query(WaitlistEntry)
            .filter(WaitlistEntry.slot_id == slot_id, WaitlistEntry.is_active.is_(True))
            .order_by(WaitlistEntry.position)
            .first()
        )

    def list_waitlist(
        self,
        db: Session,
        clinic_id: UUID,
        slot_id: Optional[UUID] = None,
    ) -> List[WaitlistEntry]:
        q = db.query(WaitlistEntry).filter(
            WaitlistEntry.clinic_id == clinic_id,
            WaitlistEntry.is_active.is_(True),
        )
        if slot_id:
            q = q.filter(WaitlistEntry.slot_id == slot_id)
        return q.order_by(WaitlistEntry.slot_id, WaitlistEntry.position).all()



appointment_repo = AppointmentRepository()
