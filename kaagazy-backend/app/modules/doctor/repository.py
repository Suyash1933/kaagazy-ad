"""Doctor repository — all database access for Doctor models lives here."""

import logging
from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.modules.doctor.models import Doctor, DoctorAvailabilitySchedule
from app.modules.doctor.schemas import AvailabilityScheduleCreate, DoctorCreate, DoctorUpdate

logger = logging.getLogger(__name__)


class DoctorRepository:

    # ── Create ────────────────────────────────────────────────────────────────

    def create(
        self,
        db: Session,
        data: DoctorCreate,
        clinic_id: UUID,
        created_by: UUID,
        user_id: Optional[UUID] = None,
        commit: bool = True,
    ) -> Doctor:
        doctor = Doctor(
            clinic_id=clinic_id,
            user_id=user_id,
            created_by=created_by,
            name=data.name,
            specialization=data.specialization,
            department=data.department,
            registration_number=data.registration_number,
            qualifications=data.qualifications,
            experience_years=data.experience_years,
            consultation_fee=data.consultation_fee,
            room_location=data.room_location,
            phone=data.phone,
            email=data.email,
            status=data.status or "Present",
        )
        db.add(doctor)
        db.flush()  # get doctor_id before inserting schedules
        self._replace_schedules(db, doctor.doctor_id, data.availability_schedules or [])
        if commit:
            db.commit()
            db.refresh(doctor)
        return doctor

    # ── Read ──────────────────────────────────────────────────────────────────

    def get_by_id(self, db: Session, doctor_id: UUID) -> Optional[Doctor]:
        return (
            db.query(Doctor)
            .filter(Doctor.doctor_id == doctor_id, Doctor.deleted_at.is_(None))
            .first()
        )

    def list(
        self,
        db: Session,
        clinic_id: UUID,
        search: Optional[str] = None,
        department: Optional[str] = None,
        is_active: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Doctor]:
        q = db.query(Doctor).filter(
            Doctor.clinic_id == clinic_id,
            Doctor.deleted_at.is_(None),
        )
        if search:
            # Escape LIKE wildcards so user-supplied % and _ are treated as literals.
            safe = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            p = f"%{safe}%"
            q = q.filter(
                or_(
                    func.lower(Doctor.name).like(func.lower(p), escape="\\"),
                    func.lower(Doctor.specialization).like(func.lower(p), escape="\\"),
                    func.lower(Doctor.department).like(func.lower(p), escape="\\"),
                )
            )
        if department:
            q = q.filter(func.lower(Doctor.department) == department.lower())
        if is_active is not None:
            q = q.filter(Doctor.is_active == is_active)
        return q.order_by(Doctor.name).offset(skip).limit(limit).all()

    def get_departments(self, db: Session, clinic_id: UUID) -> List[str]:
        rows = (
            db.query(Doctor.department)
            .filter(
                Doctor.clinic_id == clinic_id,
                Doctor.is_active == True,
                Doctor.deleted_at.is_(None),
            )
            .distinct()
            .order_by(Doctor.department)
            .all()
        )
        return [r[0] for r in rows]

    # ── Update ────────────────────────────────────────────────────────────────

    def update(self, db: Session, doctor_id: UUID, data: DoctorUpdate, commit: bool = True) -> Optional[Doctor]:
        doctor = self.get_by_id(db, doctor_id)
        if not doctor:
            return None

        for field, value in data.model_dump(
            exclude_unset=True, exclude={"availability_schedules"}
        ).items():
            setattr(doctor, field, value)

        if data.availability_schedules is not None:
            # Replace schedules atomically within the same transaction to avoid
            # the TOCTOU race where a concurrent appointment booking could slip
            # through the window between the DELETE and the new INSERTs.
            self._replace_schedules(db, doctor_id, data.availability_schedules)

        if commit:
            db.commit()
            db.refresh(doctor)
        else:
            db.flush()
        return doctor

    # ── Delete ────────────────────────────────────────────────────────────────

    def delete(self, db: Session, doctor_id: UUID, deleted_by: Optional[UUID] = None, commit: bool = True) -> None:
        doctor = self.get_by_id(db, doctor_id)
        if not doctor:
            return
        doctor.deleted_at = datetime.now(timezone.utc)
        doctor.deleted_by = deleted_by
        if commit:
            db.commit()
        else:
            db.flush()

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _replace_schedules(
        self,
        db: Session,
        doctor_id: UUID,
        schedules: List[AvailabilityScheduleCreate],
    ) -> None:
        """Delete existing schedules and insert the new set in one transaction."""
        db.query(DoctorAvailabilitySchedule).filter(
            DoctorAvailabilitySchedule.doctor_id == doctor_id
        ).delete(synchronize_session="fetch")
        for s in schedules:
            db.add(
                DoctorAvailabilitySchedule(
                    doctor_id=doctor_id,
                    day_of_week=s.day_of_week,
                    start_time=s.start_time,
                    end_time=s.end_time,
                    slot_duration_minutes=s.slot_duration_minutes,
                )
            )


doctor_repo = DoctorRepository()