from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_routed_db, ensure_test_db_user, CurrentUser
from app.core.audit import write_audit_log
from app.core.compliance_audit import write_compliance_log
from app.core.constants import (
    ACCESS_DENIED_DETAIL,
    PATIENT_DETAIL_ROUTE,
    PATIENTS_ROUTE,
)
from app.core.db import get_db  # kept for other modules
from app.core.logging_context import get_ip_address
from app.core.responses import BaseAPIResponse
from app.core.utils import utcnow
from app.modules.patient.models import Patient
from app.modules.patient.schemas import (
    PatientFullCreate,
    PatientFullResponse,
    PatientPatchUpdate,
    PatientResponse,
)
from app.modules.patient.services import patient_service

router = APIRouter()


def _require_patient_clinic(
    db: Session, patient_id: UUID, clinic_id: UUID | None
) -> None:
    """Raise 403 if the patient does not belong to the caller's clinic."""
    if clinic_id is None:
        return  # AUTH_ENABLED=False (dev/test)
    row = db.query(Patient.clinic_id).filter(Patient.patient_id == patient_id).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found"
        )
    if row.clinic_id != clinic_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=ACCESS_DENIED_DETAIL
        )


@router.post(
    PATIENTS_ROUTE,
    response_model=BaseAPIResponse[PatientFullResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_patient(
    patient_in: PatientFullCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(ensure_test_db_user),
):
    patient_in.clinic_id = current_user.clinic_id
    patient = patient_service.create_patient_full(
        db=db, data=patient_in, created_by=current_user.user_id
    )
    write_audit_log(
        db, user_id=current_user.user_id,
        action="CREATE", resource_type="patient",
        resource_id=str(patient.patient_id),
        detail=f"Patient created: {patient.first_name} {patient.last_name}",
    )
    return BaseAPIResponse(success=True, data=patient, timestamp=utcnow())


@router.get(
    PATIENT_DETAIL_ROUTE,
    response_model=BaseAPIResponse[PatientFullResponse],
)
def get_patient(
    patient_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(ensure_test_db_user),
):
    _require_patient_clinic(db, patient_id, current_user.clinic_id)
    patient = patient_service.get_patient_full(db=db, patient_id=patient_id)
    write_compliance_log(
        user_id=current_user.user_id,
        action="SELECT",
        table_name="patients",
        record_id=patient_id,
        patient_id=patient_id,
        ip_address=get_ip_address(),
        success=True,
    )
    return BaseAPIResponse(success=True, data=patient, timestamp=utcnow())


@router.get(
    PATIENTS_ROUTE,
    response_model=BaseAPIResponse[list[PatientResponse]],
)
def list_patients(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(ensure_test_db_user),
):
    patients = patient_service.get_patients(
        db=db, skip=skip, limit=limit, clinic_id=current_user.clinic_id
    )
    write_compliance_log(
        user_id=current_user.user_id,
        action="SELECT",
        table_name="patients",
        record_id=None,
        ip_address=get_ip_address(),
        changes={"skip": skip, "limit": limit, "returned": len(patients)},
        success=True,
    )
    return BaseAPIResponse(success=True, data=patients, timestamp=utcnow())


@router.patch(
    PATIENT_DETAIL_ROUTE,
    response_model=BaseAPIResponse[PatientFullResponse],
)
def update_patient(
    patient_id: UUID,
    patient_in: PatientPatchUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(ensure_test_db_user),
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
    _require_patient_clinic(db, patient_id, current_user.clinic_id)
    patient = patient_service.update_patient_by_tables(
        db=db, patient_id=patient_id, data=patient_in
    )
    write_audit_log(
        db, user_id=current_user.user_id,
        action="UPDATE", resource_type="patient",
        resource_id=str(patient_id),
        detail="Patient record updated",
    )
    return BaseAPIResponse(success=True, data=patient, timestamp=utcnow())


@router.delete(
    PATIENT_DETAIL_ROUTE,
    response_model=BaseAPIResponse[PatientResponse],
)
def delete_patient(
    patient_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(ensure_test_db_user),
):
    _require_patient_clinic(db, patient_id, current_user.clinic_id)
    patient = patient_service.delete_patient(db=db, patient_id=patient_id)
    write_audit_log(
        db, user_id=current_user.user_id,
        action="DELETE", resource_type="patient",
        resource_id=str(patient_id),
        detail="Patient soft-deleted",
    )
    return BaseAPIResponse(success=True, data=patient, timestamp=utcnow())
