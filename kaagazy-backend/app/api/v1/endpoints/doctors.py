import logging
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, get_current_user
from app.core.audit import write_audit_log, write_audit_log_inline
from app.core.constants import ACCESS_DENIED_DETAIL, ROLE_ADMIN
from app.core.db import get_db
from app.core.responses import BaseAPIResponse
from app.core.utils import utcnow
from app.modules.doctor.models import Doctor
from app.modules.doctor.schemas import (
    DoctorCreate,
    DoctorListItem,
    DoctorResponse,
    DoctorRosterItem,
    DoctorStatusUpdate,
    DoctorUpdate,
)
from app.modules.doctor.services import doctor_service

logger = logging.getLogger(__name__)

router = APIRouter()


# ── Auth helpers ──────────────────────────────────────────────────────────────

def _require_same_clinic(doctor: Doctor, clinic_id: Optional[UUID]) -> None:
    """Raise 403 if the doctor does not belong to the caller's clinic.

    Note: clinic_id should never be None for authenticated users — the
    get_current_user dependency always resolves a clinic.  We raise 403
    rather than silently skipping the check so that any misconfigured token
    without a clinic is rejected instead of being granted access.
    """
    if clinic_id is None:
        raise HTTPException(status_code=403, detail=ACCESS_DENIED_DETAIL)
    if doctor.clinic_id != clinic_id:
        raise HTTPException(status_code=403, detail=ACCESS_DENIED_DETAIL)


def _require_admin(current_user: CurrentUser) -> None:
    if current_user.role != ROLE_ADMIN:
        raise HTTPException(status_code=403, detail="Only Admin users can perform this action.")


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/doctors", response_model=BaseAPIResponse[DoctorResponse], status_code=201)
def create_doctor(
    doctor_in: DoctorCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_admin(current_user)
    doctor = doctor_service.create_doctor(
        db=db,
        data=doctor_in,
        clinic_id=current_user.clinic_id,
        created_by=current_user.user_id,
        commit=False,
    )
    write_audit_log_inline(
        db=db,
        user_id=current_user.user_id,
        action="CREATE_DOCTOR",
        resource_type="doctor",
        resource_id=str(doctor.doctor_id),
        detail=f"clinic_id={current_user.clinic_id} dept={doctor.department}",
    )
    db.commit()
    db.refresh(doctor)
    logger.info(
        "CREATE_DOCTOR success: doctor_id=%s clinic_id=%s created_by=%s",
        doctor.doctor_id,
        current_user.clinic_id,
        current_user.user_id,
    )
    return BaseAPIResponse(success=True, data=DoctorResponse.model_validate(doctor), timestamp=utcnow())


@router.get("/doctors", response_model=BaseAPIResponse[List[DoctorListItem]])
def list_doctors(
    search: Optional[str] = Query(None, max_length=200),
    department: Optional[str] = Query(None, max_length=100),
    is_active: Optional[bool] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doctors = doctor_service.list_doctors(
        db=db,
        clinic_id=current_user.clinic_id,
        search=search,
        department=department,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )
    write_audit_log(
        db=db,
        user_id=current_user.user_id,
        action="LIST_DOCTORS",
        resource_type="doctor",
        detail=f"clinic_id={current_user.clinic_id} department={department!r} is_active={is_active} skip={skip} limit={limit} results={len(doctors)}",
    )
    logger.info(
        "LIST_DOCTORS: clinic_id=%s results=%d",
        current_user.clinic_id,
        len(doctors),
    )
    return BaseAPIResponse(
        success=True,
        data=[DoctorListItem.model_validate(d) for d in doctors],
        timestamp=utcnow(),
    )


@router.get("/doctors/roster", response_model=BaseAPIResponse[List[DoctorRosterItem]])
def list_roster(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return all active doctors with their availability schedules.

    Used by the Roster page calendar view.  This is a dedicated endpoint so the
    frontend can request exactly the DoctorRosterItem shape without the extra
    fields returned by the full DoctorResponse, and without needing to pass any
    filter params.
    """
    doctors = doctor_service.list_doctors(
        db=db,
        clinic_id=current_user.clinic_id,
        is_active=True,
    )
    write_audit_log(
        db=db,
        user_id=current_user.user_id,
        action="LIST_ROSTER",
        resource_type="doctor",
        detail=f"clinic_id={current_user.clinic_id} results={len(doctors)}",
    )
    logger.info(
        "LIST_ROSTER: clinic_id=%s results=%d",
        current_user.clinic_id,
        len(doctors),
    )
    return BaseAPIResponse(
        success=True,
        data=[DoctorRosterItem.model_validate(d) for d in doctors],
        timestamp=utcnow(),
    )


@router.get("/doctors/departments", response_model=BaseAPIResponse[List[str]])
def list_departments(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    departments = doctor_service.get_departments(db=db, clinic_id=current_user.clinic_id)
    write_audit_log(
        db=db,
        user_id=current_user.user_id,
        action="LIST_DEPARTMENTS",
        resource_type="doctor",
        detail=f"clinic_id={current_user.clinic_id} count={len(departments)}",
    )
    logger.info(
        "LIST_DEPARTMENTS: clinic_id=%s count=%d",
        current_user.clinic_id,
        len(departments),
    )
    return BaseAPIResponse(success=True, data=departments, timestamp=utcnow())


@router.get("/doctors/{doctor_id}", response_model=BaseAPIResponse[DoctorResponse])
def get_doctor(
    doctor_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doctor = doctor_service.get_doctor(db=db, doctor_id=doctor_id)
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    _require_same_clinic(doctor, current_user.clinic_id)
    write_audit_log(
        db=db,
        user_id=current_user.user_id,
        action="GET_DOCTOR",
        resource_type="doctor",
        resource_id=str(doctor_id),
        detail=f"clinic_id={current_user.clinic_id}",
    )
    logger.info(
        "GET_DOCTOR: doctor_id=%s clinic_id=%s requested_by=%s",
        doctor_id,
        current_user.clinic_id,
        current_user.user_id,
    )
    return BaseAPIResponse(success=True, data=DoctorResponse.model_validate(doctor), timestamp=utcnow())


@router.put("/doctors/{doctor_id}", response_model=BaseAPIResponse[DoctorResponse])
def update_doctor(
    doctor_id: UUID,
    doctor_in: DoctorUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_admin(current_user)
    existing = doctor_service.get_doctor(db=db, doctor_id=doctor_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Doctor not found")
    _require_same_clinic(existing, current_user.clinic_id)
    doctor = doctor_service.update_doctor(db=db, doctor_id=doctor_id, data=doctor_in, commit=False)
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    write_audit_log_inline(
        db=db,
        user_id=current_user.user_id,
        action="UPDATE_DOCTOR",
        resource_type="doctor",
        resource_id=str(doctor_id),
        detail=f"clinic_id={current_user.clinic_id} fields={list(doctor_in.model_dump(exclude_unset=True).keys())}",
    )
    db.commit()
    db.refresh(doctor)
    logger.info(
        "UPDATE_DOCTOR success: doctor_id=%s clinic_id=%s updated_by=%s",
        doctor_id,
        current_user.clinic_id,
        current_user.user_id,
    )
    return BaseAPIResponse(success=True, data=DoctorResponse.model_validate(doctor), timestamp=utcnow())


# PATCH /doctors/{doctor_id}/status
# Updates only the doctor's availability status (Present / Break / On Leave / Absent).
# Added because the DoctorCard kebab menu sends a single-field change; using the full
# PUT /doctors/:id body for a one-field update is unnecessarily heavy and risks
# accidentally clearing optional fields that the caller didn't include.
@router.patch("/doctors/{doctor_id}/status", response_model=BaseAPIResponse[DoctorResponse])
def update_doctor_status(
    doctor_id: UUID,
    status_in: DoctorStatusUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_admin(current_user)
    existing = doctor_service.get_doctor(db=db, doctor_id=doctor_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Doctor not found")
    _require_same_clinic(existing, current_user.clinic_id)
    previous_status = existing.status
    doctor = doctor_service.update_doctor(
        db=db,
        doctor_id=doctor_id,
        data=DoctorUpdate(status=status_in.status),
        commit=False,
    )
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    write_audit_log_inline(
        db=db,
        user_id=current_user.user_id,
        action="UPDATE_DOCTOR_STATUS",
        resource_type="doctor",
        resource_id=str(doctor_id),
        detail=f"clinic_id={current_user.clinic_id} {previous_status!r} → {status_in.status!r}",
    )
    db.commit()
    db.refresh(doctor)
    logger.info(
        "UPDATE_DOCTOR_STATUS success: doctor_id=%s %r -> %r updated_by=%s",
        doctor_id,
        previous_status,
        status_in.status,
        current_user.user_id,
    )
    return BaseAPIResponse(success=True, data=DoctorResponse.model_validate(doctor), timestamp=utcnow())


@router.delete("/doctors/{doctor_id}", response_model=BaseAPIResponse[dict], status_code=200)
def delete_doctor(
    doctor_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_admin(current_user)
    existing = doctor_service.get_doctor(db=db, doctor_id=doctor_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Doctor not found")
    _require_same_clinic(existing, current_user.clinic_id)
    doctor_service.delete_doctor(db=db, doctor_id=doctor_id, deleted_by=current_user.user_id, commit=False)
    write_audit_log_inline(
        db=db,
        user_id=current_user.user_id,
        action="DELETE_DOCTOR",
        resource_type="doctor",
        resource_id=str(doctor_id),
        detail=f"clinic_id={current_user.clinic_id}",
    )
    db.commit()
    logger.info(
        "DELETE_DOCTOR success: doctor_id=%s clinic_id=%s deleted_by=%s",
        doctor_id,
        current_user.clinic_id,
        current_user.user_id,
    )
    return BaseAPIResponse(success=True, data={"deleted": True}, timestamp=utcnow())
