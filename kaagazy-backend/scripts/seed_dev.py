#!/usr/bin/env python3
"""Seed dev DB with a clinic, doctor user, and patient."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import date
from uuid import UUID

from app.core.db import SessionLocal, Base, engine
from app.modules.clinic.models import Clinic
from app.modules.user.models import User
from app.modules.patient.models import Patient
from app.modules.patient.schemas import Gender

# Ensure all models are registered before create_all
from app.core import audit as _a  # noqa
from app.core import compliance_audit as _ca  # noqa
from app.modules.visit import models as _vm  # noqa
from app.modules.prescription import models as _pm  # noqa
from app.modules.soap_note import models as _sm  # noqa

CLINIC_ID  = UUID("22222222-2222-2222-2222-222222222222")
DOCTOR_ID  = UUID("11111111-1111-1111-1111-111111111111")
PATIENT_ID = UUID("44444444-4444-4444-4444-444444444444")


def seed() -> None:
    # Create all tables (idempotent — no-op if they already exist)
    Base.metadata.create_all(bind=engine)
    print("✓ Schema ready")

    db = SessionLocal()
    try:
        # ── Clinic ──────────────────────────────────────────────────────────────
        if not db.get(Clinic, CLINIC_ID):
            db.add(Clinic(clinic_id=CLINIC_ID, name="SwasthiQ Dev Clinic", location="Mumbai"))
            db.commit()
            print("✓ Clinic seeded")
        else:
            print("· Clinic already exists")

        # ── Doctor (User) ────────────────────────────────────────────────────────
        if not db.get(User, DOCTOR_ID):
            db.add(User(
                user_id=DOCTOR_ID,
                email="doctor@swasthiq.dev",
                first_name="Arjun",
                last_name="Sharma",
                role="Doctor",
                clinic_id=CLINIC_ID,
                is_active=True,
            ))
            db.commit()
            print("✓ Doctor seeded")
        else:
            print("· Doctor already exists")

        # ── Patient ──────────────────────────────────────────────────────────────
        if not db.get(Patient, PATIENT_ID):
            db.add(Patient(
                patient_id=PATIENT_ID,
                clinic_id=CLINIC_ID,
                created_by=DOCTOR_ID,
                first_name="Rajesh",
                last_name="Kumar",
                date_of_birth=date(1989, 5, 15),
                gender=Gender.MALE,
                contact_number="+919876543210",
            ))
            db.commit()
            print("✓ Patient seeded")
        else:
            print("· Patient already exists")

        print()
        print(f"Patient ID : {PATIENT_ID}")
        print(f"Doctor ID  : {DOCTOR_ID}")
        print()
        print("Frontend URL:")
        print(f"  /start-visit  →  /90sdiagnosis?patient_id={PATIENT_ID}&doctor_id={DOCTOR_ID}")

    finally:
        db.close()


if __name__ == "__main__":
    seed()
