"""Visit data-access layer — pure DB queries, no business logic.

PR-1: Initial skeleton with read-only helpers.
PR-2: create_visit, create_vitals, patient_exists, doctor_exists_and_is_doctor
PR-3: update_visit_soap
PR-4: finalize_visit
PR-5: get_visits_by_patient

All functions receive an open Session and return ORM objects.
Callers (service layer) are responsible for commit/rollback.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.visit.models import Visit, Vitals


# ── Read ──────────────────────────────────────────────────────────────────────


def get_visit_by_id(db: Session, visit_id: UUID) -> Optional[Visit]:
    """Return a Visit (with eagerly-loaded vitals via relationship) or None."""
    return db.query(Visit).filter(Visit.visit_id == visit_id).first()


# ── PR-2: Existence guards ────────────────────────────────────────────────────


def patient_exists(db: Session, patient_id: UUID) -> bool:
    from app.modules.patient.models import Patient  # local import avoids circular dep

    return (
        db.query(Patient.patient_id)
        .filter(Patient.patient_id == patient_id)
        .first()
        is not None
    )


def doctor_exists_and_is_doctor(db: Session, doctor_id: UUID) -> bool:
    """Return True only when user exists AND has role == 'Doctor'."""
    from app.modules.user.models import User

    user = db.query(User).filter(User.user_id == doctor_id).first()
    return user is not None and user.role == "Doctor"


# ── PR-2: Write ───────────────────────────────────────────────────────────────


def create_visit(db: Session, visit: Visit) -> Visit:
    """Add visit to session and flush to obtain DB-generated defaults.
    Caller must commit after all related records are flushed.
    """
    db.add(visit)
    db.flush()
    return visit


def create_vitals(db: Session, vitals: Vitals) -> Vitals:
    db.add(vitals)
    db.flush()
    return vitals


# ── PR-3: SOAP partial update ─────────────────────────────────────────────────


def update_visit_soap(db: Session, visit: Visit, updates: dict) -> Visit:
    """Apply a dict of SOAP field updates to an already-loaded Visit instance."""
    for key, value in updates.items():
        setattr(visit, key, value)
    db.flush()
    return visit


# ── PR-4: Finalization ────────────────────────────────────────────────────────


def finalize_visit(
    db: Session, visit: Visit, finalized_by: UUID, finalized_at: datetime
) -> Visit:
    from app.modules.visit.schemas import VisitStatus

    visit.status = VisitStatus.FINALIZED
    visit.finalized_by = finalized_by
    visit.finalized_at = finalized_at
    db.flush()
    return visit


# ── PR-5: Paginated patient history ──────────────────────────────────────────


def get_visits_by_patient(
    db: Session,
    patient_id: UUID,
    skip: int,
    limit: int,
) -> tuple[list[Visit], int]:
    """Return (visits_page, total_count) sorted by visit_date DESC."""
    q = db.query(Visit).filter(Visit.patient_id == patient_id)
    total = q.count()
    visits = q.order_by(Visit.visit_date.desc()).offset(skip).limit(limit).all()
    return visits, total
