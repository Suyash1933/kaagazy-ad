"""Business logic for Appointment, Slot, and Waitlist operations."""

from datetime import datetime, timezone
from typing import List, Optional, Union
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from app.modules.appointment.models import Appointment, AppointmentSlot, WaitlistEntry
from app.modules.appointment.schemas import (
    AppointmentCreate,
    AppointmentRescheduleRequest,
    SlotCreate,
    STATUS_TRANSITIONS,
)
from app.modules.doctor.models import Doctor


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AppointmentService:

    # ── Slots ──────────────────────────────────────────────────────────────────

    def create_slot(self, db: Session, data: SlotCreate, clinic_id: UUID) -> AppointmentSlot:
        if data.end_time <= data.start_time:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="end_time must be after start_time",
            )
        slot = AppointmentSlot(
            doctor_id=data.doctor_id,
            clinic_id=clinic_id,
            start_time=data.start_time,
            end_time=data.end_time,
            capacity=data.capacity,
        )
        db.add(slot)
        db.commit()
        db.refresh(slot)
        return slot

    def get_slot(self, db: Session, slot_id: UUID) -> Optional[AppointmentSlot]:
        return db.query(AppointmentSlot).filter(AppointmentSlot.slot_id == slot_id).first()

    def list_slots(
        self,
        db: Session,
        clinic_id: UUID,
        doctor_id: Optional[UUID] = None,
        date: Optional[datetime] = None,
        available_only: bool = False,
    ) -> List[AppointmentSlot]:
        q = db.query(AppointmentSlot).filter(AppointmentSlot.clinic_id == clinic_id)
        if doctor_id:
            q = q.filter(AppointmentSlot.doctor_id == doctor_id)
        if date:
            q = q.filter(func.date(AppointmentSlot.start_time) == date.date())
        if available_only:
            q = q.filter(
                AppointmentSlot.is_blocked == False,
                AppointmentSlot.booked_count < AppointmentSlot.capacity,
            )
        return q.order_by(AppointmentSlot.start_time).all()

    # ── Doctor availability guard ──────────────────────────────────────────────

    def _check_doctor_available(self, db: Session, doctor_id: UUID) -> None:
        """Raise 422 if doctor is on leave or marked unavailable."""
        doctor = db.query(Doctor).filter(Doctor.doctor_id == doctor_id).first()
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
    ) -> Union[Appointment, WaitlistEntry]:
        """
        Atomically lock the slot and create an appointment, or add to waitlist
        if the slot is full.
        """
        # Verify doctor availability first
        self._check_doctor_available(db, data.doctor_id)

        # Lock slot row for update
        slot = (
            db.query(AppointmentSlot)
            .filter(AppointmentSlot.slot_id == data.slot_id)
            .with_for_update()
            .first()
        )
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
        # FIX: ensure slot belongs to this clinic
        if slot.clinic_id != clinic_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Slot does not belong to this clinic",
            )

        # Slot is full → waitlist
        if slot.booked_count >= slot.capacity:
            return self._add_to_waitlist(
                db=db,
                slot=slot,
                patient_id=data.patient_id,
                doctor_id=data.doctor_id,
                clinic_id=clinic_id,
                notes=data.notes,
                added_by=booked_by,
            )

        # Book the slot
        slot.booked_count += 1
        appointment = Appointment(
            clinic_id=clinic_id,
            patient_id=data.patient_id,
            doctor_id=data.doctor_id,
            slot_id=data.slot_id,
            notes=data.notes,
            status="scheduled",
            booked_by=booked_by,
        )
        db.add(appointment)
        db.commit()
        db.refresh(appointment)
        return appointment

    def _add_to_waitlist(
        self,
        db: Session,
        slot: AppointmentSlot,
        patient_id: UUID,
        doctor_id: UUID,
        clinic_id: UUID,
        notes: Optional[str],
        added_by: UUID,
    ) -> WaitlistEntry:
        # FIX: check patient not already on active waitlist for this slot
        existing = (
            db.query(WaitlistEntry)
            .filter(
                WaitlistEntry.slot_id == slot.slot_id,
                WaitlistEntry.patient_id == patient_id,
                WaitlistEntry.is_active == True,
            )
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Patient is already on waitlist at position {existing.position}",
            )

        # Determine next position
        last = (
            db.query(func.max(WaitlistEntry.position))
            .filter(
                WaitlistEntry.slot_id == slot.slot_id,
                WaitlistEntry.is_active == True,
            )
            .scalar()
        )
        position = (last or 0) + 1
        entry = WaitlistEntry(
            clinic_id=clinic_id,
            slot_id=slot.slot_id,
            patient_id=patient_id,
            doctor_id=doctor_id,
            position=position,
            notes=notes,
            added_by=added_by,
        )
        db.add(entry)
        db.commit()
        db.refresh(entry)
        return entry

    def _promote_waitlist(self, db: Session, slot: AppointmentSlot) -> Optional[Appointment]:
        """
        FIX: When a slot frees up, auto-promote the first active waitlist entry
        to a real appointment. Called after cancel or no_show.
        Returns the newly created Appointment, or None if waitlist is empty.
        """
        next_entry = (
            db.query(WaitlistEntry)
            .filter(
                WaitlistEntry.slot_id == slot.slot_id,
                WaitlistEntry.is_active == True,
            )
            .order_by(WaitlistEntry.position)
            .first()
        )
        if not next_entry:
            return None

        # Check doctor is still available before promoting
        try:
            self._check_doctor_available(db, next_entry.doctor_id)
        except HTTPException:
            # Doctor unavailable — deactivate entry and skip promotion
            next_entry.is_active = False
            db.flush()
            return None

        # Mark waitlist entry as consumed
        next_entry.is_active = False

        # Re-lock and increment slot
        slot.booked_count += 1

        appointment = Appointment(
            clinic_id=next_entry.clinic_id,
            patient_id=next_entry.patient_id,
            doctor_id=next_entry.doctor_id,
            slot_id=slot.slot_id,
            notes=next_entry.notes,
            status="scheduled",
            booked_by=next_entry.added_by,
        )
        db.add(appointment)
        db.flush()
        return appointment

    def get_appointment(self, db: Session, appointment_id: UUID) -> Optional[Appointment]:
        return db.query(Appointment).filter(Appointment.appointment_id == appointment_id).first()

    def list_appointments(
        self,
        db: Session,
        clinic_id: UUID,
        doctor_id: Optional[UUID] = None,
        date: Optional[datetime] = None,
        patient_id: Optional[UUID] = None,
        statuses: Optional[List[str]] = None,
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
        # FIX: optional status filter (e.g. exclude terminal states for active queue)
        if statuses:
            q = q.filter(Appointment.status.in_(statuses))
        q = q.order_by(AppointmentSlot.start_time)
        return q.all()

    def list_waitlist(
        self,
        db: Session,
        clinic_id: UUID,
        slot_id: Optional[UUID] = None,
    ) -> List[WaitlistEntry]:
        """FIX: new helper to retrieve waitlist entries for a slot."""
        q = db.query(WaitlistEntry).filter(
            WaitlistEntry.clinic_id == clinic_id,
            WaitlistEntry.is_active == True,
        )
        if slot_id:
            q = q.filter(WaitlistEntry.slot_id == slot_id)
        return q.order_by(WaitlistEntry.slot_id, WaitlistEntry.position).all()

    def _transition_status(
        self,
        db: Session,
        appointment: Appointment,
        new_status: str,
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
        db.commit()
        db.refresh(appointment)
        return appointment

    def cancel_appointment(
        self,
        db: Session,
        appointment: Appointment,
        cancellation_reason: str,
        cancelled_by: UUID,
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

        # Free up the slot
        slot = (
            db.query(AppointmentSlot)
            .filter(AppointmentSlot.slot_id == appointment.slot_id)
            .with_for_update()
            .first()
        )
        if slot and slot.booked_count > 0:
            slot.booked_count -= 1

        appointment.status = "cancelled"
        appointment.cancellation_reason = cancellation_reason
        appointment.cancelled_at = _utcnow()
        appointment.cancelled_by = cancelled_by
        appointment.updated_at = _utcnow()
        db.flush()

        # FIX: promote next waitlist entry if one exists
        if slot:
            self._promote_waitlist(db, slot)

        db.commit()
        db.refresh(appointment)
        return appointment

    def reschedule_appointment(
        self,
        db: Session,
        old_appointment: Appointment,
        data: AppointmentRescheduleRequest,
        clinic_id: UUID,
        booked_by: UUID,
    ) -> Appointment:
        """
        Create a new appointment on the new slot, then cancel the old one
        with reason 'rescheduled', linking old → new via rescheduled_to_id.
        """
        # FIX: prevent rescheduling an already terminal appointment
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
        # Book new slot
        new_appt = self.book_appointment(
            db=db,
            data=new_appointment_data,
            clinic_id=clinic_id,
            booked_by=booked_by,
        )
        if isinstance(new_appt, WaitlistEntry):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="New slot is full. Rescheduling would put patient on waitlist — use a different slot.",
            )

        # Cancel old appointment preserving history
        self.cancel_appointment(
            db=db,
            appointment=old_appointment,
            cancellation_reason="rescheduled",
            cancelled_by=booked_by,
        )
        old_appointment.rescheduled_to_id = new_appt.appointment_id
        db.commit()

        db.refresh(new_appt)
        return new_appt

    def checkin_appointment(self, db: Session, appointment: Appointment) -> Appointment:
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
        db.commit()
        db.refresh(appointment)
        return appointment

    def link_visit(
        self, db: Session, appointment_id: UUID, visit_id: UUID
    ) -> Optional[Appointment]:
        """Called by the visits module after a visit is created."""
        appt = self.get_appointment(db, appointment_id)
        if not appt:
            return None
        appt.visit_id = visit_id
        db.commit()
        db.refresh(appt)
        return appt

    def confirm_appointment(self, db: Session, appointment: Appointment) -> Appointment:
        return self._transition_status(db, appointment, "confirmed")

    def complete_appointment(
        self, db: Session, appointment: Appointment, user_role: str
    ) -> Appointment:
        # FIX: use constant-safe comparison (matches ROLE_DOCTOR = "Doctor", ROLE_ADMIN = "Admin")
        if user_role not in ("Doctor", "Admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only Doctor or Admin can mark appointment as completed",
            )
        return self._transition_status(db, appointment, "completed")

    def mark_no_show(self, db: Session, appointment: Appointment) -> Appointment:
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
        # Free up the slot capacity
        slot = (
            db.query(AppointmentSlot)
            .filter(AppointmentSlot.slot_id == appointment.slot_id)
            .with_for_update()
            .first()
        )
        if slot and slot.booked_count > 0:
            slot.booked_count -= 1

        appointment.status = "no_show"
        appointment.updated_at = _utcnow()
        db.flush()

        # FIX: promote next waitlist entry
        if slot:
            self._promote_waitlist(db, slot)

        db.commit()
        db.refresh(appointment)
        return appointment

    def block_slot(self, db: Session, slot_id: UUID, clinic_id: UUID) -> AppointmentSlot:
        """FIX: new — admin blocks a slot so no new bookings can be made."""
        slot = (
            db.query(AppointmentSlot)
            .filter(AppointmentSlot.slot_id == slot_id, AppointmentSlot.clinic_id == clinic_id)
            .with_for_update()
            .first()
        )
        if not slot:
            raise HTTPException(status_code=404, detail="Slot not found")
        slot.is_blocked = True
        db.commit()
        db.refresh(slot)
        return slot

    def unblock_slot(self, db: Session, slot_id: UUID, clinic_id: UUID) -> AppointmentSlot:
        """FIX: new — admin unblocks a slot."""
        slot = (
            db.query(AppointmentSlot)
            .filter(AppointmentSlot.slot_id == slot_id, AppointmentSlot.clinic_id == clinic_id)
            .with_for_update()
            .first()
        )
        if not slot:
            raise HTTPException(status_code=404, detail="Slot not found")
        slot.is_blocked = False
        db.commit()
        db.refresh(slot)
        return slot


appointment_service = AppointmentService()