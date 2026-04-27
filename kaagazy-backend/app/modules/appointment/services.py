"""Business logic for Appointment, Slot, and Waitlist operations."""

from datetime import datetime, timedelta, timezone
from typing import List, Optional, Union
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.appointment.models import Appointment, AppointmentSlot, WaitlistEntry
from app.modules.appointment.repository import appointment_repo
from app.modules.doctor.repository import doctor_repo
from app.modules.appointment.schemas import (
    AppointmentCreate,
    AppointmentRescheduleRequest,
    SlotCreate,
    STATUS_TRANSITIONS,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AppointmentService:

    # ── Slots ──────────────────────────────────────────────────────────────────

    def create_slot(
        self, db: Session, data: SlotCreate, clinic_id: UUID, commit: bool = True
    ) -> AppointmentSlot:
        if data.end_time <= data.start_time:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="end_time must be after start_time",
            )
        return appointment_repo.create_slot(db, data, clinic_id, commit=commit)

    def get_slot(
        self, db: Session, slot_id: UUID, clinic_id: Optional[UUID] = None
    ) -> Optional[AppointmentSlot]:
        if clinic_id is None:
            return None
        return appointment_repo.get_slot_by_id(db, slot_id, clinic_id=clinic_id)

    def _auto_generate_slots(
        self,
        db: Session,
        clinic_id: UUID,
        doctor_id: UUID,
        start_date: datetime,
        end_date: datetime,
    ) -> None:
        """Idempotently create AppointmentSlot rows from DoctorAvailabilitySchedule for the given date range."""
        from app.modules.doctor.models import DoctorAvailabilitySchedule

        schedules = (
            db.query(DoctorAvailabilitySchedule)
            .filter(
                DoctorAvailabilitySchedule.doctor_id == doctor_id,
                DoctorAvailabilitySchedule.is_active.is_(True),
            )
            .all()
        )
        if not schedules:
            return

        # Schedule times are stored as local clinic time (IST = UTC+5:30).
        # Combine with date in IST so stored UTC values display correctly in the frontend.
        IST = timezone(timedelta(hours=5, minutes=30))

        sched_map = {s.day_of_week: s for s in schedules}
        current = start_date.date()
        end = end_date.date()
        created = 0

        while current <= end:
            schedule = sched_map.get(current.weekday())  # 0=Monday, 6=Sunday
            if schedule:
                duration = timedelta(minutes=schedule.slot_duration_minutes)
                slot_start = datetime.combine(current, schedule.start_time).replace(tzinfo=IST)
                day_end = datetime.combine(current, schedule.end_time).replace(tzinfo=IST)
                while slot_start + duration <= day_end:
                    slot_end = slot_start + duration
                    if not appointment_repo.slot_exists(db, doctor_id, slot_start):
                        db.add(AppointmentSlot(
                            doctor_id=doctor_id,
                            clinic_id=clinic_id,
                            start_time=slot_start,
                            end_time=slot_end,
                            capacity=1,
                        ))
                        created += 1
                    slot_start = slot_end
            current += timedelta(days=1)

        if created:
            db.commit()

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
        if doctor_id:
            if start_date and end_date:
                self._auto_generate_slots(db, clinic_id, doctor_id, start_date, end_date)
            elif date:
                self._auto_generate_slots(db, clinic_id, doctor_id, date, date)
        return appointment_repo.list_slots(db, clinic_id, doctor_id, date, available_only, start_date, end_date)

    def block_slot(
        self, db: Session, slot_id: UUID, clinic_id: UUID, commit: bool = True
    ) -> AppointmentSlot:
        slot = appointment_repo._get_slot_by_id_unscoped(db, slot_id, for_update=True)
        if not slot:
            raise HTTPException(status_code=404, detail="Slot not found")
        if slot.clinic_id != clinic_id:
            raise HTTPException(status_code=403, detail="Access denied")
        slot.is_blocked = True
        if commit:
            db.commit()
            db.refresh(slot)
        else:
            db.flush()
        return slot

    def unblock_slot(
        self, db: Session, slot_id: UUID, clinic_id: UUID, commit: bool = True
    ) -> AppointmentSlot:
        slot = appointment_repo._get_slot_by_id_unscoped(db, slot_id, for_update=True)
        if not slot:
            raise HTTPException(status_code=404, detail="Slot not found")
        if slot.clinic_id != clinic_id:
            raise HTTPException(status_code=403, detail="Access denied")
        slot.is_blocked = False
        if commit:
            db.commit()
            db.refresh(slot)
        else:
            db.flush()
        return slot

    # ── Doctor availability guard ──────────────────────────────────────────────

    def _check_doctor_available(self, db: Session, doctor_id: UUID) -> None:
        """Raise 422 if doctor is on leave or marked unavailable."""
        doctor = doctor_repo.get_by_id(db=db, doctor_id=doctor_id)
        if not doctor:
            raise HTTPException(status_code=404, detail="Doctor not found")
        if doctor.status in ("On Leave", "Absent"):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Cannot book appointment: doctor is currently '{doctor.status}'",
            )
        if not doctor.is_active:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Cannot book appointment: doctor is inactive",
            )

    # ── Appointments ──────────────────────────────────────────────────────────

    def book_appointment(
        self,
        db: Session,
        data: AppointmentCreate,
        clinic_id: UUID,
        booked_by: UUID,
        commit: bool = True,
    ) -> Union[Appointment, WaitlistEntry]:
        """
        Atomically lock the slot and create an appointment, or add to waitlist
        if the slot is full.
        """
        self._check_doctor_available(db, data.doctor_id)

        slot = appointment_repo._get_slot_by_id_unscoped(db, data.slot_id, for_update=True)
        if not slot:
            raise HTTPException(status_code=404, detail="Slot not found")
        if slot.is_blocked:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="This slot is blocked and cannot be booked",
            )
        if slot.doctor_id != data.doctor_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Slot does not belong to the specified doctor",
            )
        if slot.clinic_id != clinic_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Slot does not belong to this clinic",
            )

        if slot.booked_count >= slot.capacity:
            return self._add_to_waitlist(
                db=db,
                slot=slot,
                patient_id=data.patient_id,
                doctor_id=data.doctor_id,
                clinic_id=clinic_id,
                notes=data.notes,
                added_by=booked_by,
                commit=commit,
            )

        # Safe: slot row is held with FOR UPDATE (get_slot_by_id for_update=True),
        # so no other transaction can read or modify booked_count until we commit.
        slot.booked_count += 1
        return appointment_repo.create_appointment(
            db,
            clinic_id=clinic_id,
            patient_id=data.patient_id,
            doctor_id=data.doctor_id,
            slot_id=data.slot_id,
            notes=data.notes,
            status="scheduled",
            booked_by=booked_by,
            commit=commit,
        )

    def _add_to_waitlist(
        self,
        db: Session,
        slot: AppointmentSlot,
        patient_id: UUID,
        doctor_id: UUID,
        clinic_id: UUID,
        notes: Optional[str],
        added_by: UUID,
        commit: bool = True,
    ) -> WaitlistEntry:
        existing = appointment_repo.get_active_waitlist_entry(db, slot.slot_id, patient_id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Patient is already on waitlist at position {existing.position}",
            )
        position = appointment_repo.get_max_waitlist_position(db, slot.slot_id) + 1
        return appointment_repo.create_waitlist_entry(
            db,
            clinic_id=clinic_id,
            slot_id=slot.slot_id,
            patient_id=patient_id,
            doctor_id=doctor_id,
            position=position,
            notes=notes,
            added_by=added_by,
            commit=commit,
        )

    def _promote_waitlist(self, db: Session, slot: AppointmentSlot) -> Optional[Appointment]:
        """
        When a slot frees up, auto-promote the first active waitlist entry to a real
        appointment. Called inside cancel / no_show — always within caller's transaction.
        """
        next_entry = appointment_repo.get_next_waitlist_entry(db, slot.slot_id)
        if not next_entry:
            return None

        try:
            self._check_doctor_available(db, next_entry.doctor_id)
        except HTTPException:
            next_entry.is_active = False
            db.flush()
            return None

        next_entry.is_active = False
        # Same FOR UPDATE lock held by the outer cancel/no_show call — safe to increment.
        slot.booked_count += 1

        appt = appointment_repo.create_appointment(
            db,
            clinic_id=next_entry.clinic_id,
            patient_id=next_entry.patient_id,
            doctor_id=next_entry.doctor_id,
            slot_id=slot.slot_id,
            notes=next_entry.notes,
            status="scheduled",
            booked_by=next_entry.added_by,
            commit=False,
        )
        return appt

    def get_appointment(
        self, db: Session, appointment_id: UUID, clinic_id: Optional[UUID] = None
    ) -> Optional[Appointment]:
        if clinic_id is None:
            return None
        return appointment_repo.get_appointment_by_id(db, appointment_id, clinic_id=clinic_id)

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
        return appointment_repo.list_appointments(db, clinic_id, doctor_id, date, patient_id, statuses, start_date, end_date)

    def list_waitlist(
        self,
        db: Session,
        clinic_id: UUID,
        slot_id: Optional[UUID] = None,
    ) -> List[WaitlistEntry]:
        return appointment_repo.list_waitlist(db, clinic_id, slot_id)

    def _transition_status(
        self,
        db: Session,
        appointment: Appointment,
        new_status: str,
        commit: bool = True,
    ) -> Appointment:
        current = appointment.status
        allowed = STATUS_TRANSITIONS.get(current, [])
        if new_status not in allowed:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    f"Cannot transition from '{current}' to '{new_status}'. "
                    f"Allowed next statuses: {allowed}"
                ),
            )
        appointment.status = new_status
        appointment.updated_at = _utcnow()
        if commit:
            db.commit()
            db.refresh(appointment)
        else:
            db.flush()
        return appointment

    def cancel_appointment(
        self,
        db: Session,
        appointment: Appointment,
        cancellation_reason: str,
        cancelled_by: UUID,
        commit: bool = True,
    ) -> Appointment:
        if not cancellation_reason or not cancellation_reason.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="cancellation_reason is required when cancelling an appointment",
            )

        current = appointment.status
        allowed = STATUS_TRANSITIONS.get(current, [])
        if "cancelled" not in allowed:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Cannot cancel an appointment with status '{current}'",
            )

        slot = appointment_repo._get_slot_by_id_unscoped(db, appointment.slot_id, for_update=True)
        if slot and slot.booked_count > 0:
            slot.booked_count -= 1

        appointment.status = "cancelled"
        appointment.cancellation_reason = cancellation_reason
        appointment.cancelled_at = _utcnow()
        appointment.cancelled_by = cancelled_by
        appointment.updated_at = _utcnow()
        db.flush()

        if slot:
            self._promote_waitlist(db, slot)

        if commit:
            db.commit()
            db.refresh(appointment)
        else:
            db.flush()
        return appointment

    def reschedule_appointment(
        self,
        db: Session,
        old_appointment: Appointment,
        data: AppointmentRescheduleRequest,
        clinic_id: UUID,
        booked_by: UUID,
        commit: bool = True,
    ) -> Appointment:
        """
        Create a new appointment on the new slot, then cancel the old one
        with reason 'rescheduled', linking old → new via rescheduled_to_id.
        """
        if old_appointment.status in ("cancelled", "completed", "no_show"):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Cannot reschedule an appointment with status '{old_appointment.status}'",
            )

        new_appointment_data = AppointmentCreate(
            patient_id=old_appointment.patient_id,
            doctor_id=old_appointment.doctor_id,
            slot_id=data.new_slot_id,
            notes=data.notes or old_appointment.notes,
        )
        new_appt = self.book_appointment(
            db=db,
            data=new_appointment_data,
            clinic_id=clinic_id,
            booked_by=booked_by,
            commit=False,
        )
        if isinstance(new_appt, WaitlistEntry):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="New slot is full. Rescheduling would put patient on waitlist — use a different slot.",
            )

        self.cancel_appointment(
            db=db,
            appointment=old_appointment,
            cancellation_reason="rescheduled",
            cancelled_by=booked_by,
            commit=False,
        )
        old_appointment.rescheduled_to_id = new_appt.appointment_id

        if commit:
            db.commit()
            db.refresh(new_appt)
        else:
            db.flush()
        return new_appt

    def checkin_appointment(
        self, db: Session, appointment: Appointment, commit: bool = True
    ) -> Appointment:
        """Sets status to in_progress and stamps arrived_at."""
        current = appointment.status
        allowed = STATUS_TRANSITIONS.get(current, [])
        if "in_progress" not in allowed:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    f"Cannot check-in from status '{current}'. "
                    "Appointment must be 'confirmed' first."
                ),
            )
        appointment.status = "in_progress"
        appointment.arrived_at = _utcnow()
        appointment.updated_at = _utcnow()
        if commit:
            db.commit()
            db.refresh(appointment)
        else:
            db.flush()
        return appointment

    def link_visit(
        self, db: Session, appointment_id: UUID, visit_id: UUID
    ) -> Optional[Appointment]:
        """Called by the visits module after a visit is created."""
        appt = appointment_repo._get_appointment_by_id_unscoped(db, appointment_id)
        if not appt:
            return None
        appt.visit_id = visit_id
        db.commit()
        db.refresh(appt)
        return appt

    def confirm_appointment(
        self, db: Session, appointment: Appointment, commit: bool = True
    ) -> Appointment:
        return self._transition_status(db, appointment, "confirmed", commit=commit)

    def complete_appointment(
        self, db: Session, appointment: Appointment, user_role: str, commit: bool = True
    ) -> Appointment:
        if user_role not in ("Doctor", "Admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only Doctor or Admin can mark appointment as completed",
            )
        return self._transition_status(db, appointment, "completed", commit=commit)

    def mark_no_show(
        self, db: Session, appointment: Appointment, commit: bool = True
    ) -> Appointment:
        current = appointment.status
        allowed = STATUS_TRANSITIONS.get(current, [])
        if "no_show" not in allowed:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    f"Cannot mark no_show from status '{current}'. "
                    "Appointment must be 'confirmed' first."
                ),
            )

        slot = appointment_repo._get_slot_by_id_unscoped(db, appointment.slot_id, for_update=True)
        if slot and slot.booked_count > 0:
            slot.booked_count -= 1

        appointment.status = "no_show"
        appointment.updated_at = _utcnow()
        db.flush()

        if slot:
            self._promote_waitlist(db, slot)

        if commit:
            db.commit()
            db.refresh(appointment)
        else:
            db.flush()
        return appointment


appointment_service = AppointmentService()
