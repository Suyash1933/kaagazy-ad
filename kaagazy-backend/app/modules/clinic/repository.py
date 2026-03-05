"""Clinic repository — all database access for the Clinic model lives here."""

from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.clinic.models import Clinic
from app.modules.user.models import User


class ClinicRepository:
    def get_by_id(self, db: Session, clinic_id: UUID) -> Clinic | None:
        return db.query(Clinic).filter(Clinic.clinic_id == clinic_id).first()

    def get_by_user_id(self, db: Session, user_id: UUID) -> Clinic | None:
        """Look up the clinic linked to a user. Returns None if the user has no clinic."""
        user = db.query(User).filter(User.user_id == user_id).first()
        if not user or not user.clinic_id:
            return None
        return db.query(Clinic).filter(Clinic.clinic_id == user.clinic_id).first()

    def save(self, db: Session, clinic: Clinic) -> Clinic:
        """Persist a new or modified Clinic and return the refreshed instance."""
        db.add(clinic)
        db.commit()
        db.refresh(clinic)
        return clinic

    def update(self, db: Session, clinic: Clinic) -> Clinic:
        """Commit in-place changes to an already-tracked Clinic instance."""
        db.commit()
        db.refresh(clinic)
        return clinic


clinic_repo = ClinicRepository()
