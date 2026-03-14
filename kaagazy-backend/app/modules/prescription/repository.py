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


def get_prescriptions_by_visit(db: Session, visit_id: UUID) -> list[Prescription]:
    return (
        db.query(Prescription)
        .options(joinedload(Prescription.medications))
        .filter(Prescription.visit_id == visit_id)
        .order_by(Prescription.prescribed_at.desc())
        .all()
    )
