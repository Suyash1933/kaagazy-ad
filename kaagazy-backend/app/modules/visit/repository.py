"""Visit data-access layer — pure DB queries, no business logic."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.constants import ROLE_DOCTOR
from app.modules.visit.enums import VisitStatus
from app.modules.visit.models import Visit, Vitals


def get_visit_by_id(db: Session, visit_id: UUID) -> Optional[Visit]:
    return db.query(Visit).filter(Visit.visit_id == visit_id).first()


def get_patient_clinic_id(db: Session, patient_id: UUID) -> Optional[UUID]:
    """Return the clinic_id for a patient, or None if the patient doesn't exist."""
    from app.modules.patient.models import Patient

    row = db.query(Patient.clinic_id).filter(Patient.patient_id == patient_id).first()
    return row.clinic_id if row is not None else None


def patient_exists(db: Session, patient_id: UUID) -> bool:
    from app.modules.patient.models import Patient  # local import avoids circular dep

    return (
        db.query(Patient.patient_id)
        .filter(Patient.patient_id == patient_id)
        .first()
        is not None
    )


def doctor_exists_and_is_doctor(db: Session, doctor_id: UUID) -> bool:
    from app.modules.user.models import User
    from app.modules.doctor.models import Doctor
    

    # Accept a users row with role=Doctor
    user = db.query(User).filter(User.user_id == doctor_id).first()
    if user is not None and user.role == "Doctor":
        return True
    # Also accept a direct doctor_id from the doctors table
    doctor = db.query(Doctor).filter(Doctor.doctor_id == doctor_id).first()
    return doctor is not None and doctor.is_active


def create_visit(db: Session, visit: Visit) -> Visit:
    db.add(visit)
    db.flush()
    return visit


def create_vitals(db: Session, vitals: Vitals) -> Vitals:
    db.add(vitals)
    db.flush()
    return vitals


def update_visit_fields(db: Session, visit: Visit, updates: dict) -> Visit:
    """Apply a dict of field updates to a Visit row (operates on visits table)."""
    for key, value in updates.items():
        setattr(visit, key, value)
    db.flush()
    return visit


def get_vitals_by_visit(db: Session, visit_id: UUID) -> Optional[Vitals]:
    return db.query(Vitals).filter(Vitals.visit_id == visit_id).first()


def upsert_vitals(db: Session, visit_id: UUID, updates: dict, recorded_by: UUID) -> Vitals:
    vitals = get_vitals_by_visit(db, visit_id)
    if vitals is None:
        vitals = Vitals(visit_id=visit_id, recorded_by=recorded_by, **updates)
        db.add(vitals)
    else:
        for key, value in updates.items():
            setattr(vitals, key, value)
    db.flush()
    return vitals


def finalize_visit(
    db: Session, visit: Visit, finalized_by: UUID, finalized_at: datetime
) -> Visit:
    visit.status = VisitStatus.FINALIZED
    visit.finalized_by = finalized_by
    visit.finalized_at = finalized_at
    db.flush()
    return visit


def get_visits_by_patient(
    db: Session,
    patient_id: UUID,
    skip: int,
    limit: int,
) -> tuple[list[Visit], int]:
    q = db.query(Visit).filter(Visit.patient_id == patient_id)
    total = q.count()
    visits = q.order_by(Visit.visit_date.desc()).offset(skip).limit(limit).all()
    return visits, total


def get_vitals_trend_by_patient(
    db: Session,
    patient_id: UUID,
    limit: int = 12,
) -> list[tuple[Vitals, object]]:
    """Return (Vitals, visit_date) tuples for a patient, latest N readings DESC."""
    return (
        db.query(Vitals, Visit.visit_date)
        .join(Visit, Vitals.visit_id == Visit.visit_id)
        .filter(Visit.patient_id == patient_id)
        .order_by(Visit.visit_date.desc())
        .limit(limit)
        .all()
    )
