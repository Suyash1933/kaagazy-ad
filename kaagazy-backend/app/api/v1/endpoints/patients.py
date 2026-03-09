from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, CurrentUser
from app.core.compliance_audit import write_compliance_log  # PR-A5: SELECT audit
from app.core.db import get_db
from app.core.logging_context import get_ip_address  # PR-A5
from app.core.responses import BaseAPIResponse
from app.modules.patient.schemas import (
    PatientFullCreate,
    PatientFullResponse,
    PatientFullUpdate,
    PatientPatchUpdate,
    PatientResponse,
)
from app.modules.patient.services import patient_service

router = APIRouter()


def _now():
    return datetime.now(timezone.utc)


@router.post(
    "/patients",
    response_model=BaseAPIResponse[PatientFullResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_patient(
    patient_in: PatientFullCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = patient_service.create_patient_full(
        db=db, data=patient_in, created_by=current_user.user_id
    )
    return BaseAPIResponse(success=True, data=patient, timestamp=_now())


@router.get(
    "/patients/{patient_id}",
    response_model=BaseAPIResponse[PatientFullResponse],
)
def get_patient(
    patient_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = patient_service.get_patient_full(db=db, patient_id=patient_id)
    # PR-A5: Log every individual patient read for compliance (HIPAA audit trail).
    # Non-blocking — failure here never affects the response to the caller.
    write_compliance_log(
        user_id=current_user.user_id,
        action="SELECT",
        table_name="patients",
        record_id=patient_id,
        patient_id=patient_id,
        ip_address=get_ip_address(),
        success=True,
    )
    return BaseAPIResponse(success=True, data=patient, timestamp=_now())


@router.get(
    "/patients",
    response_model=BaseAPIResponse[list[PatientResponse]],
)
def list_patients(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    clinic_id: Optional[UUID] = Query(None),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patients = patient_service.get_patients(
        db=db, skip=skip, limit=limit, clinic_id=clinic_id
    )
    # PR-A5: Log list access — record_id is None for list operations.
    write_compliance_log(
        user_id=current_user.user_id,
        action="SELECT",
        table_name="patients",
        record_id=None,
        ip_address=get_ip_address(),
        changes={"skip": skip, "limit": limit, "returned": len(patients)},
        success=True,
    )
    return BaseAPIResponse(success=True, data=patients, timestamp=_now())


@router.patch(
    "/patients/{patient_id}",
    response_model=BaseAPIResponse[PatientFullResponse],
)
def update_patient(
    patient_id: UUID,
    patient_in: PatientPatchUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Update patient using table-based structure.
    Only updates provided fields. Uses transactions for atomicity.

    Request body should be grouped by table names:
    {
        "patients": {"blood_group": "O+", "marital_status": "Married"},
        "patient_contacts": {"email": "new@example.com"},
        "patient_addresses": {"city": "Noida", "state": "UP"},
        "insurance": {"provider": "ABC Insurance"},
        "medical_profiles": {"current_medications": "Aspirin"},
        "patient_preferences": {"appointment_reminders": true},
        "emergency_contacts": [{"name": "John", "contact_number": "+91..."}]
    }
    """
    patient = patient_service.update_patient_by_tables(
        db=db, patient_id=patient_id, data=patient_in
    )
    return BaseAPIResponse(success=True, data=patient, timestamp=_now())


@router.delete(
    "/patients/{patient_id}",
    response_model=BaseAPIResponse[PatientResponse],
)
def delete_patient(
    patient_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = patient_service.delete_patient(db=db, patient_id=patient_id)
    return BaseAPIResponse(success=True, data=patient, timestamp=_now())
