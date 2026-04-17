from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, get_current_user
from app.core.constants import ACCESS_DENIED_DETAIL, ROLE_ADMIN
from app.core.db import get_db
from app.core.responses import BaseAPIResponse
from app.core.utils import utcnow
from app.modules.doctor.models import Doctor
from app.modules.doctor.schemas import DoctorCreate, DoctorListItem, DoctorResponse, DoctorUpdate, DoctorStatusUpdate
from app.modules.doctor.services import doctor_service
from app.modules.doctor.schemas import DoctorRosterItem
router = APIRouter()



def _require_same_clinic(doctor: Doctor, clinic_id: Optional[UUID]) -> None:
    if clinic_id is None:
        return
    if doctor.clinic_id != clinic_id:
        raise HTTPException(status_code=403, detail=ACCESS_DENIED_DETAIL)


def _require_admin(current_user: CurrentUser) -> None:
    if current_user.role != ROLE_ADMIN:
        raise HTTPException(status_code=403, detail="Only Admin users can perform this action.")


@router.post("/doctors", response_model=BaseAPIResponse[DoctorResponse], status_code=201)
def create_doctor(doctor_in: DoctorCreate, current_user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    _require_admin(current_user)
    doctor = doctor_service.create_doctor(db=db, data=doctor_in, clinic_id=current_user.clinic_id, created_by=current_user.user_id)
    return BaseAPIResponse(success=True, data=DoctorResponse.model_validate(doctor), timestamp=utcnow())


@router.get("/doctors", response_model=BaseAPIResponse[List[DoctorListItem]])
def list_doctors(
    search: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doctors = doctor_service.list_doctors(db=db, clinic_id=current_user.clinic_id, search=search, department=department, is_active=is_active, skip=skip, limit=limit)
    return BaseAPIResponse(success=True, data=[DoctorListItem.model_validate(d) for d in doctors], timestamp=utcnow())


@router.get("/doctors/departments", response_model=BaseAPIResponse[List[str]])
def list_departments(current_user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return BaseAPIResponse(success=True, data=doctor_service.get_departments(db=db, clinic_id=current_user.clinic_id), timestamp=utcnow())

@router.get("/doctors/roster", response_model=BaseAPIResponse[List[DoctorRosterItem]])
def get_roster(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doctors = doctor_service.list_doctors(
        db=db,
        clinic_id=current_user.clinic_id,
        is_active=True,
    )
    return BaseAPIResponse(
        success=True,
        data=[DoctorRosterItem.model_validate(d) for d in doctors],
        timestamp=utcnow(),
    )

@router.get("/doctors/{doctor_id}", response_model=BaseAPIResponse[DoctorResponse])
def get_doctor(doctor_id: UUID, current_user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    doctor = doctor_service.get_doctor(db=db, doctor_id=doctor_id)
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    _require_same_clinic(doctor, current_user.clinic_id)
    return BaseAPIResponse(success=True, data=DoctorResponse.model_validate(doctor), timestamp=utcnow())


@router.put("/doctors/{doctor_id}", response_model=BaseAPIResponse[DoctorResponse])
def update_doctor(doctor_id: UUID, doctor_in: DoctorUpdate, current_user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    _require_admin(current_user)
    existing = doctor_service.get_doctor(db=db, doctor_id=doctor_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Doctor not found")
    _require_same_clinic(existing, current_user.clinic_id)
    doctor = doctor_service.update_doctor(db=db, doctor_id=doctor_id, data=doctor_in)
    return BaseAPIResponse(success=True, data=DoctorResponse.model_validate(doctor), timestamp=utcnow())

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
    doctor = doctor_service.update_doctor(db=db, doctor_id=doctor_id, data=DoctorUpdate(status=status_in.status))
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
    doctor_service.delete_doctor(db=db, doctor_id=doctor_id)
    return BaseAPIResponse(success=True, data={"deleted": True}, timestamp=utcnow())