"""Appointment API endpoints — /api/v1/appointments and /api/v1/slots."""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, get_current_user
from app.core.constants import ROLE_ADMIN, ROLE_DOCTOR, ROLE_RECEPTIONIST
from app.core.db import get_db
from app.core.responses import BaseAPIResponse
from app.core.utils import utcnow
from app.modules.appointment.models import Appointment, AppointmentSlot, WaitlistEntry
from app.modules.appointment.schemas import (
    AppointmentCancelRequest,
    AppointmentCheckinResponse,
    AppointmentCreate,
    AppointmentListItem,
    AppointmentRescheduleRequest,
    AppointmentResponse,
    SlotCreate,
    SlotResponse,
    WaitlistEntryResponse,
)
from app.modules.appointment.services import appointment_service

router = APIRouter()


# ─── helpers ──────────────────────────────────────────────────────────────────

def _require_roles(current_user: CurrentUser, *roles: str) -> None:
    if current_user.role not in roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Action restricted to: {', '.join(roles)}",
        )


def _require_clinic_appointment(appointment: Appointment, clinic_id: Optional[UUID]) -> None:
    if clinic_id and appointment.clinic_id != clinic_id:
        raise HTTPException(status_code=403, detail="Access denied")


def _require_clinic_slot(slot: AppointmentSlot, clinic_id: Optional[UUID]) -> None:
    if clinic_id and slot.clinic_id != clinic_id:
        raise HTTPException(status_code=403, detail="Access denied")


# ─── Slot endpoints ────────────────────────────────────────────────────────────

@router.post(
    "/slots",
    response_model=BaseAPIResponse[SlotResponse],
    status_code=201,
    summary="Create a new appointment slot",
)
def create_slot(
    data: SlotCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(current_user, ROLE_ADMIN, ROLE_RECEPTIONIST)
    slot = appointment_service.create_slot(db=db, data=data, clinic_id=current_user.clinic_id)
    return BaseAPIResponse(success=True, data=SlotResponse.model_validate(slot), timestamp=utcnow())


@router.get(
    "/slots",
    response_model=BaseAPIResponse[List[SlotResponse]],
    summary="List slots for a clinic (optionally filtered by doctor/date/availability)",
)
def list_slots(
    doctor_id: Optional[UUID] = Query(None),
    date: Optional[datetime] = Query(None),
    available_only: bool = Query(False, description="Return only bookable (non-blocked, not full) slots"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    slots = appointment_service.list_slots(
        db=db,
        clinic_id=current_user.clinic_id,
        doctor_id=doctor_id,
        date=date,
        available_only=available_only,
    )
    return BaseAPIResponse(
        success=True,
        data=[SlotResponse.model_validate(s) for s in slots],
        timestamp=utcnow(),
    )


# FIX: new — GET a single slot by ID
@router.get(
    "/slots/{slot_id}",
    response_model=BaseAPIResponse[SlotResponse],
    summary="Get a single slot by ID",
)
def get_slot(
    slot_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    slot = appointment_service.get_slot(db, slot_id)
    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found")
    _require_clinic_slot(slot, current_user.clinic_id)
    return BaseAPIResponse(success=True, data=SlotResponse.model_validate(slot), timestamp=utcnow())


# FIX: new — block/unblock a slot (Admin only)
@router.put(
    "/slots/{slot_id}/block",
    response_model=BaseAPIResponse[SlotResponse],
    summary="Block a slot (Admin only) — prevents new bookings",
)
def block_slot(
    slot_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(current_user, ROLE_ADMIN)
    slot = appointment_service.block_slot(db, slot_id, current_user.clinic_id)
    return BaseAPIResponse(success=True, data=SlotResponse.model_validate(slot), timestamp=utcnow())


@router.put(
    "/slots/{slot_id}/unblock",
    response_model=BaseAPIResponse[SlotResponse],
    summary="Unblock a slot (Admin only)",
)
def unblock_slot(
    slot_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(current_user, ROLE_ADMIN)
    slot = appointment_service.unblock_slot(db, slot_id, current_user.clinic_id)
    return BaseAPIResponse(success=True, data=SlotResponse.model_validate(slot), timestamp=utcnow())


# FIX: new — GET waitlist for a slot
@router.get(
    "/slots/{slot_id}/waitlist",
    response_model=BaseAPIResponse[List[WaitlistEntryResponse]],
    summary="Get active waitlist entries for a slot",
)
def get_slot_waitlist(
    slot_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(current_user, ROLE_ADMIN, ROLE_RECEPTIONIST)
    slot = appointment_service.get_slot(db, slot_id)
    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found")
    _require_clinic_slot(slot, current_user.clinic_id)
    entries = appointment_service.list_waitlist(db, current_user.clinic_id, slot_id)
    return BaseAPIResponse(
        success=True,
        data=[WaitlistEntryResponse.model_validate(e) for e in entries],
        timestamp=utcnow(),
    )


# ─── Appointment CRUD ──────────────────────────────────────────────────────────

@router.post(
    "/appointments",
    response_model=BaseAPIResponse,
    status_code=201,
    summary="Book an appointment (slot-locked atomically). If slot is full, a waitlist entry is created.",
)
def book_appointment(
    data: AppointmentCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(current_user, ROLE_ADMIN, ROLE_RECEPTIONIST)
    result = appointment_service.book_appointment(
        db=db,
        data=data,
        clinic_id=current_user.clinic_id,
        booked_by=current_user.user_id,
    )
    if isinstance(result, WaitlistEntry):
        return BaseAPIResponse(
            success=True,
            data=WaitlistEntryResponse.model_validate(result),
            timestamp=utcnow(),
        )
    return BaseAPIResponse(
        success=True,
        data=AppointmentResponse.model_validate(result),
        timestamp=utcnow(),
    )


@router.get(
    "/appointments",
    response_model=BaseAPIResponse[List[AppointmentListItem]],
    summary="List appointments — supports ?date=today&doctor_id=...&status=scheduled,confirmed",
)
def list_appointments(
    doctor_id: Optional[UUID] = Query(None),
    patient_id: Optional[UUID] = Query(None),
    date: Optional[datetime] = Query(None),
    # FIX: new — optional comma-separated status filter, e.g. "scheduled,confirmed"
    statuses: Optional[str] = Query(
        None,
        description="Comma-separated statuses to include, e.g. 'scheduled,confirmed,in_progress'",
    ),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    status_list: Optional[List[str]] = None
    if statuses:
        status_list = [s.strip() for s in statuses.split(",") if s.strip()]

    appointments = appointment_service.list_appointments(
        db=db,
        clinic_id=current_user.clinic_id,
        doctor_id=doctor_id,
        date=date,
        patient_id=patient_id,
        statuses=status_list,
    )
    return BaseAPIResponse(
        success=True,
        data=[AppointmentListItem.model_validate(a) for a in appointments],
        timestamp=utcnow(),
    )


@router.get(
    "/appointments/{appointment_id}",
    response_model=BaseAPIResponse[AppointmentResponse],
    summary="Get a single appointment by ID",
)
def get_appointment(
    appointment_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    appt = appointment_service.get_appointment(db, appointment_id)
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    _require_clinic_appointment(appt, current_user.clinic_id)
    return BaseAPIResponse(
        success=True,
        data=AppointmentResponse.model_validate(appt),
        timestamp=utcnow(),
    )


# ─── Status transitions ────────────────────────────────────────────────────────

@router.put(
    "/appointments/{appointment_id}/confirm",
    response_model=BaseAPIResponse[AppointmentResponse],
    summary="Confirm a scheduled appointment (Admin / Receptionist)",
)
def confirm_appointment(
    appointment_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(current_user, ROLE_ADMIN, ROLE_RECEPTIONIST)
    appt = appointment_service.get_appointment(db, appointment_id)
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    _require_clinic_appointment(appt, current_user.clinic_id)
    appt = appointment_service.confirm_appointment(db, appt)
    return BaseAPIResponse(success=True, data=AppointmentResponse.model_validate(appt), timestamp=utcnow())


@router.put(
    "/appointments/{appointment_id}/cancel",
    response_model=BaseAPIResponse[AppointmentResponse],
    summary="Cancel an appointment — cancellation_reason required (422 if missing)",
)
def cancel_appointment(
    appointment_id: UUID,
    body: AppointmentCancelRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # FIX: Doctor can also cancel their own appointments (e.g. emergency leave)
    _require_roles(current_user, ROLE_ADMIN, ROLE_RECEPTIONIST, ROLE_DOCTOR)
    appt = appointment_service.get_appointment(db, appointment_id)
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    _require_clinic_appointment(appt, current_user.clinic_id)
    
    if current_user.role == ROLE_DOCTOR:
        from app.modules.doctor.models import Doctor  # ← add this
        from sqlalchemy import or_
        doctor = db.query(Doctor).filter(
            or_(
                Doctor.user_id == current_user.user_id,
                Doctor.doctor_id == current_user.user_id,
            )
        ).first()
        if not doctor or doctor.doctor_id != appt.doctor_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Doctors can only cancel their own appointments",
            )
    appt = appointment_service.cancel_appointment(
        db=db,
        appointment=appt,
        cancellation_reason=body.cancellation_reason,
        cancelled_by=current_user.user_id,
    )
    return BaseAPIResponse(success=True, data=AppointmentResponse.model_validate(appt), timestamp=utcnow())


@router.put(
    "/appointments/{appointment_id}/reschedule",
    response_model=BaseAPIResponse[AppointmentResponse],
    summary="Reschedule: creates new appointment, cancels old with reason='rescheduled'",
)
def reschedule_appointment(
    appointment_id: UUID,
    body: AppointmentRescheduleRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(current_user, ROLE_ADMIN, ROLE_RECEPTIONIST)
    appt = appointment_service.get_appointment(db, appointment_id)
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    _require_clinic_appointment(appt, current_user.clinic_id)
    new_appt = appointment_service.reschedule_appointment(
        db=db,
        old_appointment=appt,
        data=body,
        clinic_id=current_user.clinic_id,
        booked_by=current_user.user_id,
    )
    return BaseAPIResponse(success=True, data=AppointmentResponse.model_validate(new_appt), timestamp=utcnow())


@router.post(
    "/appointments/{appointment_id}/checkin",
    response_model=BaseAPIResponse[AppointmentCheckinResponse],
    summary="Check-in: sets status to in_progress, stamps arrived_at (Admin / Receptionist)",
)
def checkin_appointment(
    appointment_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(current_user, ROLE_ADMIN, ROLE_RECEPTIONIST)
    appt = appointment_service.get_appointment(db, appointment_id)
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    _require_clinic_appointment(appt, current_user.clinic_id)
    appt = appointment_service.checkin_appointment(db, appt)
    return BaseAPIResponse(
        success=True,
        data=AppointmentCheckinResponse.model_validate(appt),
        timestamp=utcnow(),
    )


@router.put(
    "/appointments/{appointment_id}/complete",
    response_model=BaseAPIResponse[AppointmentResponse],
    summary="Mark appointment as completed (Doctor / Admin only)",
)
def complete_appointment(
    appointment_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(current_user, ROLE_DOCTOR, ROLE_ADMIN)
    appt = appointment_service.get_appointment(db, appointment_id)
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    _require_clinic_appointment(appt, current_user.clinic_id)

    # Doctor can only complete their own appointments
    if current_user.role == ROLE_DOCTOR:
        from app.modules.doctor.models import Doctor
        from sqlalchemy import or_
        doctor = db.query(Doctor).filter(
            or_(
                Doctor.user_id == current_user.user_id,
                Doctor.doctor_id == current_user.user_id,
            )
        ).first()
        
        
        if not doctor or doctor.doctor_id != appt.doctor_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Doctors can only complete their own appointments",
            )

    appt = appointment_service.complete_appointment(db, appt, current_user.role)
    return BaseAPIResponse(success=True, data=AppointmentResponse.model_validate(appt), timestamp=utcnow())


@router.put(
    "/appointments/{appointment_id}/no-show",
    response_model=BaseAPIResponse[AppointmentResponse],
    summary="Mark appointment as no_show (requires confirmed status first)",
)
def mark_no_show(
    appointment_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(current_user, ROLE_ADMIN, ROLE_RECEPTIONIST)
    appt = appointment_service.get_appointment(db, appointment_id)
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    _require_clinic_appointment(appt, current_user.clinic_id)
    appt = appointment_service.mark_no_show(db, appt)
    return BaseAPIResponse(success=True, data=AppointmentResponse.model_validate(appt), timestamp=utcnow())