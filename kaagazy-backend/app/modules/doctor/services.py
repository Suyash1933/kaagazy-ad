"""Doctor service — business logic only; all DB access delegated to DoctorRepository."""

import logging
from datetime import time as t
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.doctor.models import Doctor
from app.modules.doctor.repository import doctor_repo
from app.modules.doctor.schemas import AvailabilityScheduleCreate, DoctorCreate, DoctorUpdate

logger = logging.getLogger(__name__)


class DoctorService:

    def create_doctor(
        self,
        db: Session,
        data: DoctorCreate,
        clinic_id: UUID,
        created_by: UUID,
        user_id: Optional[UUID] = None,
        commit: bool = True,
    ) -> Doctor:
        return doctor_repo.create(
            db=db,
            data=data,
            clinic_id=clinic_id,
            created_by=created_by,
            user_id=user_id,
            commit=commit,
        )

    def list_doctors(
        self,
        db: Session,
        clinic_id: UUID,
        search: Optional[str] = None,
        department: Optional[str] = None,
        is_active: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Doctor]:
        return doctor_repo.list(
            db=db,
            clinic_id=clinic_id,
            search=search,
            department=department,
            is_active=is_active,
            skip=skip,
            limit=limit,
        )

    def get_doctor(self, db: Session, doctor_id: UUID) -> Optional[Doctor]:
        return doctor_repo.get_by_id(db=db, doctor_id=doctor_id)

    def update_doctor(self, db: Session, doctor_id: UUID, data: DoctorUpdate, commit: bool = True) -> Optional[Doctor]:
        return doctor_repo.update(db=db, doctor_id=doctor_id, data=data, commit=commit)

    def delete_doctor(self, db: Session, doctor_id: UUID, deleted_by=None, commit: bool = True) -> None:
        doctor_repo.delete(db=db, doctor_id=doctor_id, deleted_by=deleted_by, commit=commit)

    def get_departments(self, db: Session, clinic_id: UUID) -> List[str]:
        return doctor_repo.get_departments(db=db, clinic_id=clinic_id)

    def seed_test_doctor(self, db: Session, clinic_id: UUID, created_by: UUID) -> Doctor:
        # Re-use repo list to find by name to avoid duplicating query logic
        matches = doctor_repo.list(db, clinic_id, search="Dr. Rajesh Kumar")
        existing = next((d for d in matches if d.name == "Dr. Rajesh Kumar"), None)
        if existing:
            logger.info("SEED_TEST_DOCTOR: already exists doctor_id=%s clinic_id=%s", existing.doctor_id, clinic_id)
            return existing
        data = DoctorCreate(
            name="Dr. Rajesh Kumar",
            specialization="Cardiology",
            department="Cardiology",
            registration_number="MCI-12345",
            qualifications="MBBS, MD, DM (Cardiology)",
            experience_years=15,
            consultation_fee=1500,
            room_location="Room 201, 2nd Floor",
            phone="+91 98765 43210",
            email="rajesh.kumar@clinic.com",
            status="Present",
            availability_schedules=[
                AvailabilityScheduleCreate(
                    day_of_week=i,
                    start_time=t(9, 0),
                    end_time=t(17, 0),
                    slot_duration_minutes=15,
                )
                for i in range(5)
            ],
        )
        doctor = self.create_doctor(db, data, clinic_id, created_by)
        logger.info("SEED_TEST_DOCTOR: created doctor_id=%s clinic_id=%s created_by=%s", doctor.doctor_id, clinic_id, created_by)
        return doctor


doctor_service = DoctorService()