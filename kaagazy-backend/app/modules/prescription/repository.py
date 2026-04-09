"""Prescription data-access layer."""

from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.modules.prescription.models import Medication, Prescription


def create_prescription(db: Session, prescription: Prescription) -> Prescription:
    db.add(prescription)
    db.flush()
    return prescription


def create_medication(db: Session, medication: Medication) -> Medication:
    db.add(medication)
    db.flush()
    return medication


def get_prescription_by_id(db: Session, prescription_id: UUID) -> Optional[Prescription]:
    return (
        db.query(Prescription)
        .options(joinedload(Prescription.medications))
        .filter(Prescription.prescription_id == prescription_id)
        .first()
    )


def replace_medications(
    db: Session,
    prescription: Prescription,
    new_medications: list[Medication],
) -> None:
    """Clear all existing medication rows and insert the new list atomically."""
    prescription.medications.clear()
    db.flush()  # remove orphans before re-inserting
    for med in new_medications:
        prescription.medications.append(med)
    db.flush()


def delete_prescription(db: Session, prescription: Prescription) -> None:
    db.delete(prescription)
    db.flush()


def get_prescriptions_by_visit(db: Session, visit_id: UUID) -> list[Prescription]:
    return (
        db.query(Prescription)
        .options(joinedload(Prescription.medications))
        .filter(Prescription.visit_id == visit_id)
        .order_by(Prescription.prescribed_at.desc())
        .all()
    )


def get_prescriptions_by_patient_id(
    db: Session, patient_id: UUID
) -> list[Prescription]:
    """All prescriptions across every visit for a patient, newest first."""
    from app.modules.visit.models import Visit

    return (
        db.query(Prescription)
        .join(Visit, Visit.visit_id == Prescription.visit_id)
        .options(joinedload(Prescription.medications))
        .filter(Visit.patient_id == patient_id)
        .order_by(Prescription.prescribed_at.desc())
        .all()
    )
