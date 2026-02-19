from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.clinic.models import Clinic
from app.modules.clinic.schemas import ClinicCreate
from app.modules.user.models import User


class ClinicService:
    def create_clinic(
        self, db: Session, clinic_in: ClinicCreate, created_by: UUID
    ) -> Clinic:
        """Create a new clinic and associate with the creator user."""

        # 1. Create clinic row
        clinic = Clinic(
            name=clinic_in.name,
            location=clinic_in.location,
            company_size=clinic_in.company_size,
            website=clinic_in.website,
            created_by=created_by,
        )
        db.add(clinic)
        db.flush()  # To get the clinic_id

        # 2. Update user row with clinic_id (Assuming user is part of the clinic)
        user = db.query(User).filter(User.user_id == created_by).first()
        if user:
            user.clinic_id = clinic.clinic_id
            db.add(user)

        db.commit()
        db.refresh(clinic)
        return clinic


clinic_service = ClinicService()
