from datetime import time as t
from typing import List, Optional
from uuid import UUID

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.modules.doctor.models import Doctor, DoctorAvailabilitySchedule
from app.modules.doctor.schemas import AvailabilityScheduleCreate, DoctorCreate, DoctorUpdate


class DoctorService:

    def create_doctor(self, db: Session, data: DoctorCreate, clinic_id: UUID, created_by: UUID, user_id: Optional[UUID] = None) -> Doctor:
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
        db.flush()
        for s in (data.availability_schedules or []):
            db.add(DoctorAvailabilitySchedule(
                doctor_id=doctor.doctor_id,
                day_of_week=s.day_of_week,
                start_time=s.start_time,
                end_time=s.end_time,
                slot_duration_minutes=s.slot_duration_minutes,
            ))
        db.commit()
        db.refresh(doctor)
        return doctor

    def list_doctors(self, db: Session, clinic_id: UUID, search: Optional[str] = None, department: Optional[str] = None, is_active: Optional[bool] = None, skip: int = 0, limit: int = 100) -> List[Doctor]:
        q = db.query(Doctor).filter(Doctor.clinic_id == clinic_id)
        if search:
            p = f"%{search}%"
            q = q.filter(or_(
                func.lower(Doctor.name).like(func.lower(p)),
                func.lower(Doctor.specialization).like(func.lower(p)),
                func.lower(Doctor.department).like(func.lower(p)),
            ))
        if department:
            q = q.filter(func.lower(Doctor.department) == department.lower())
        if is_active is not None:
            q = q.filter(Doctor.is_active == is_active)
        return q.order_by(Doctor.name).offset(skip).limit(limit).all()

    def get_doctor(self, db: Session, doctor_id: UUID) -> Optional[Doctor]:
        return db.query(Doctor).filter(Doctor.doctor_id == doctor_id).first()

    def update_doctor(self, db: Session, doctor_id: UUID, data: DoctorUpdate) -> Optional[Doctor]:
        doctor = self.get_doctor(db, doctor_id)
        if not doctor:
            return None
        for field, value in data.model_dump(exclude_unset=True, exclude={"availability_schedules"}).items():
            setattr(doctor, field, value)
        if data.availability_schedules is not None:
            db.query(DoctorAvailabilitySchedule).filter(DoctorAvailabilitySchedule.doctor_id == doctor_id).delete()
            for s in data.availability_schedules:
                db.add(DoctorAvailabilitySchedule(
                    doctor_id=doctor_id,
                    day_of_week=s.day_of_week,
                    start_time=s.start_time,
                    end_time=s.end_time,
                    slot_duration_minutes=s.slot_duration_minutes,
                ))
        db.commit()
        db.refresh(doctor)
        return doctor
    
    def delete_doctor(self, db: Session, doctor_id: UUID) -> None:
        # Schedules are deleted automatically via CASCADE on the FK
        db.query(Doctor).filter(Doctor.doctor_id == doctor_id).delete()
        db.commit()

    def get_departments(self, db: Session, clinic_id: UUID) -> List[str]:
        rows = db.query(Doctor.department).filter(Doctor.clinic_id == clinic_id, Doctor.is_active == True).distinct().order_by(Doctor.department).all()
        return [r[0] for r in rows]

    def seed_test_doctor(self, db: Session, clinic_id: UUID, created_by: UUID) -> Doctor:
        existing = db.query(Doctor).filter(Doctor.clinic_id == clinic_id, Doctor.name == "Dr. Rajesh Kumar").first()
        if existing:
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
                AvailabilityScheduleCreate(day_of_week=i, start_time=t(9, 0), end_time=t(17, 0), slot_duration_minutes=15)
                for i in range(5)
            ],
        )
        return self.create_doctor(db, data, clinic_id, created_by)


doctor_service = DoctorService()