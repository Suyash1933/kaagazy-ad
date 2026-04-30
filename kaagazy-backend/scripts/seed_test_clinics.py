#!/usr/bin/env python3
"""Seed test clinics for staging environment testing.

Creates two test clinics:
  1. Cloud Test Clinic  — uses the main staging database (cloud-only workflow)
  2. Hybrid Test Clinic — uses the test database (offline-first + sync workflow)

Usage:
    cd kaagazy-backend

    # Seed cloud clinic in main DB:
    python scripts/seed_test_clinics.py --type cloud

    # Seed hybrid clinic in test DB:
    python scripts/seed_test_clinics.py --type hybrid

    # Reset all test data (delete test clinics and their data):
    python scripts/seed_test_clinics.py --reset
"""

import argparse
import sys
import os
from datetime import date, datetime, timezone
from uuid import UUID

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from sqlalchemy import text
from app.core.db import Base, engine, test_engine, SessionLocal, TestSessionLocal
from app.core import audit as _a          # noqa
from app.core import compliance_audit as _ca  # noqa
from app.modules.visit import models as _vm  # noqa
from app.modules.prescription import models as _pm  # noqa
from app.modules.soap_note import models as _sm  # noqa

from app.modules.clinic.models import Clinic
from app.modules.user.models import User
from app.modules.patient.models import Patient
from app.modules.patient.schemas import Gender

# ── Fixed test IDs ─────────────────────────────────────────────────────────────
CLOUD_CLINIC_ID = UUID("cc000000-0000-0000-0000-000000000001")
CLOUD_DOCTOR_ID = UUID("cd000000-0000-0000-0000-000000000001")
CLOUD_PATIENT_ID = UUID("cp000000-0000-0000-0000-000000000001")

HYBRID_CLINIC_ID = UUID("hc000000-0000-0000-0000-000000000001")
HYBRID_DOCTOR_ID = UUID("hd000000-0000-0000-0000-000000000001")
HYBRID_PATIENT_ID = UUID("00000000-0000-0000-0000-000000000001")

TEST_CLINIC_IDS = [CLOUD_CLINIC_ID, HYBRID_CLINIC_ID]


def seed_clinic(db, clinic_id, clinic_name, doctor_id, doctor_email, patient_id):
    """Seed a test clinic with a doctor and a sample patient."""
    # Clinic
    if not db.get(Clinic, clinic_id):
        db.add(Clinic(
            clinic_id=clinic_id,
            name=clinic_name,
            location="Test Environment",
            onboarding_status="completed",
        ))
        db.commit()
        print(f"  + Clinic: {clinic_name}")
    else:
        print(f"  . Clinic already exists: {clinic_name}")

    # Doctor
    if not db.get(User, doctor_id):
        db.add(User(
            user_id=doctor_id,
            email=doctor_email,
            first_name="Test",
            last_name="Doctor",
            role="Doctor",
            clinic_id=clinic_id,
            is_active=True,
        ))
        db.commit()
        print(f"  + Doctor: {doctor_email}")
    else:
        print(f"  . Doctor already exists")

    # Patient
    if not db.get(Patient, patient_id):
        db.add(Patient(
            patient_id=patient_id,
            clinic_id=clinic_id,
            created_by=doctor_id,
            first_name="Test",
            last_name="Patient",
            date_of_birth=date(1990, 1, 1),
            gender=Gender.MALE,
            contact_number="+919000000001",
        ))
        db.commit()
        print(f"  + Patient: Test Patient")
    else:
        print(f"  . Patient already exists")


def seed_cloud():
    """Seed cloud test clinic in the main database."""
    print("\n--- Cloud Test Clinic (main DB) ---")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_clinic(
            db,
            CLOUD_CLINIC_ID,
            "Cloud Test Clinic",
            CLOUD_DOCTOR_ID,
            "cloud-doctor@test.kaagazy.com",
            CLOUD_PATIENT_ID,
        )
    finally:
        db.close()


def seed_hybrid():
    """Seed hybrid test clinic in the test database."""
    print("\n--- Hybrid Test Clinic (test DB) ---")
    if test_engine is None:
        print("ERROR: TEST_DATABASE_URL is not configured.")
        print("Set TEST_DATABASE_URL in .env or Lambda environment variables.")
        sys.exit(1)

    Base.metadata.create_all(bind=test_engine)
    db = TestSessionLocal()
    try:
        seed_clinic(
            db,
            HYBRID_CLINIC_ID,
            "Hybrid Test Clinic",
            HYBRID_DOCTOR_ID,
            "hybrid-doctor@test.kaagazy.com",
            HYBRID_PATIENT_ID,
        )
    finally:
        db.close()


def reset_test_data():
    """Delete all test data from both databases. Safe — only deletes known test IDs."""
    print("\n--- Resetting test data ---")

    # Tables to clean in reverse dependency order
    TABLES = [
        "soap_notes", "medications", "prescriptions", "vitals", "visits",
        "patient_preferences", "medical_profiles", "insurance",
        "emergency_contacts", "patient_addresses", "patient_contacts",
        "allergies", "patients", "users", "clinics",
    ]

    def clean_db(session_cls, db_engine, label, clinic_ids):
        if session_cls is None or db_engine is None:
            print(f"  Skipping {label} — not configured")
            return
        db = session_cls()
        try:
            for table in TABLES:
                try:
                    if table in ("users", "clinics"):
                        db.execute(text(
                            f"DELETE FROM {table} WHERE clinic_id IN :ids"
                        ).bindparams(ids=tuple(str(c) for c in clinic_ids)))
                    elif table == "patients":
                        db.execute(text(
                            f"DELETE FROM {table} WHERE clinic_id IN :ids"
                        ).bindparams(ids=tuple(str(c) for c in clinic_ids)))
                    # Child tables are cascade-deleted via FK constraints
                except Exception:
                    pass  # Table may not exist yet
            db.commit()
            print(f"  + {label}: test data cleared")
        except Exception as e:
            db.rollback()
            print(f"  ! {label}: {e}")
        finally:
            db.close()

    clean_db(SessionLocal, engine, "Main DB", [CLOUD_CLINIC_ID])
    clean_db(TestSessionLocal, test_engine, "Test DB", [HYBRID_CLINIC_ID])
    print("Done. Run seed again to recreate test data.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed or reset test clinics.")
    parser.add_argument(
        "--type",
        choices=["cloud", "hybrid", "both"],
        default="both",
        help="Which clinic type to seed (default: both)",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete all test data from both databases",
    )
    args = parser.parse_args()

    if args.reset:
        reset_test_data()
    else:
        if args.type in ("cloud", "both"):
            seed_cloud()
        if args.type in ("hybrid", "both"):
            seed_hybrid()

    print("\nTest Clinic IDs:")
    print(f"  Cloud:  {CLOUD_CLINIC_ID}")
    print(f"  Hybrid: {HYBRID_CLINIC_ID}")
