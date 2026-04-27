#!/usr/bin/env python3
"""Seed dev DB with a complete demo dataset.

Creates:
  • Clinic + Doctor user
  • Rajesh Kumar — fully populated patient profile
      - contact, address, emergency contact
      - 4 allergies (one life-threatening, one severe, one moderate, one mild)
      - insurance, medical profile, preferences
  • 8 visits with realistic vitals spread over the past 60 days
  • 3 drugs in drug_master
  • 1 prescription (on the most recent visit) with 2 medications

Usage:
    cd kaagazy-backend
    python scripts/seed_dev.py
    python scripts/seed_dev.py --clinic-id <uuid> --doctor-id <uuid>
"""

import argparse
import sys
import os
import random
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Fix Windows console encoding
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Ensure all models are registered before create_all
from app.core.db import SessionLocal, Base, engine
from app.core import audit as _a          # noqa
from app.core import compliance_audit as _ca  # noqa
from app.modules.visit import models as _vm  # noqa
from app.modules.prescription import models as _pm  # noqa
from app.modules.soap_note import models as _sm  # noqa

from app.modules.clinic.models import Clinic
from app.modules.user.models import User
from app.modules.patient.models import (
    Patient,
    PatientContact,
    PatientAddress,
    EmergencyContact,
    Allergy,
    Insurance,
    MedicalProfile,
    PatientPreferences,
)
from app.modules.patient.schemas import Gender, AllergySeverity, AllergyReactionType
from app.modules.visit.models import Visit, Vitals
from app.modules.visit.schemas import VisitStatus, VisitType, TemperatureUnit, WeightUnit, HeightUnit
from app.modules.prescription.models import DrugMaster, Prescription, Medication
from app.modules.prescription.schemas import PrescriptionStatus
from app.modules.doctor.models import Doctor, DoctorAvailabilitySchedule  # noqa – registers tables for create_all
# ── Fixed IDs (must match frontend constants.ts) ──────────────────────────────
DEFAULT_CLINIC_ID   = UUID("22222222-2222-2222-2222-222222222222")
DEFAULT_DOCTOR_ID   = UUID("11111111-1111-1111-1111-111111111111")
DEFAULT_PATIENT_ID  = UUID("44444444-4444-4444-4444-444444444444")
DEFAULT_PATIENT2_ID = UUID("55555555-5555-5555-5555-555555555555")


def jitter(base: float, spread: float, decimals: int = 1) -> float:
    return round(base + (random.random() - 0.5) * spread, decimals)


def seed(clinic_id: UUID, doctor_id: UUID, patient_id: UUID, patient2_id: UUID = DEFAULT_PATIENT2_ID) -> None:
    Base.metadata.create_all(bind=engine)
    print("✓ Schema ready\n")
    CLINIC_ID   = clinic_id
    DOCTOR_ID   = doctor_id
    PATIENT_ID  = patient_id
    PATIENT2_ID = patient2_id

    db = SessionLocal()
    try:
        # ── Clinic ────────────────────────────────────────────────────────────
        if not db.get(Clinic, CLINIC_ID):
            db.add(Clinic(clinic_id=CLINIC_ID, name="SwasthiQ Dev Clinic", location="Mumbai"))
            db.commit()
            print("✓ Clinic seeded")
        else:
            print("· Clinic already exists")

        # ── Doctor ────────────────────────────────────────────────────────────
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

        # ── Patient (core) ────────────────────────────────────────────────────
        if not db.get(Patient, PATIENT_ID):
            db.add(Patient(
                patient_id=PATIENT_ID,
                clinic_id=CLINIC_ID,
                created_by=DOCTOR_ID,
                first_name="Rajesh",
                last_name="Kumar",
                date_of_birth=date(1989, 5, 15),
                gender=Gender.MALE,
                blood_group="B+",
                marital_status="Married",
                occupation="Software Engineer",
                contact_number="+919876543210",
            ))
            db.commit()
            print("✓ Patient seeded")
        else:
            print("· Patient already exists")

        # ── Patient Contact ────────────────────────────────────────────────────
        from sqlalchemy import select
        has_contact = db.execute(
            select(PatientContact).where(PatientContact.patient_id == PATIENT_ID)
        ).scalars().first()
        if not has_contact:
            # Derive a unique aadhar from the last 12 hex digits of patient_id
            aadhar = str(PATIENT_ID).replace("-", "")[-12:]
            db.add(PatientContact(
                patient_id=PATIENT_ID,
                contact_number="+919876543210",
                alternate_contact_number="+919876500000",
                email="rajesh.kumar@example.com",
                aadhar_number=aadhar,
            ))
            db.commit()
            print("✓ Patient contact seeded")
        else:
            print("· Patient contact already exists")

        # ── Patient Address ────────────────────────────────────────────────────
        has_address = db.execute(
            select(PatientAddress).where(PatientAddress.patient_id == PATIENT_ID)
        ).scalars().first()
        if not has_address:
            db.add(PatientAddress(
                patient_id=PATIENT_ID,
                address="42, Shivaji Nagar, Andheri West",
                city="Mumbai",
                state="Maharashtra",
                pincode="400053",
            ))
            db.commit()
            print("✓ Patient address seeded")
        else:
            print("· Patient address already exists")

        # ── Emergency Contact ──────────────────────────────────────────────────
        has_emergency = db.execute(
            select(EmergencyContact).where(EmergencyContact.patient_id == PATIENT_ID)
        ).scalars().first()
        if not has_emergency:
            db.add(EmergencyContact(
                patient_id=PATIENT_ID,
                contact_priority=1,
                name="Priya Kumar",
                relationship_="Spouse",
                contact_number="+919812345678",
                email="priya.kumar@example.com",
                address="42, Shivaji Nagar, Andheri West",
                city="Mumbai",
                state="Maharashtra",
                pincode="400053",
            ))
            db.commit()
            print("✓ Emergency contact seeded")
        else:
            print("· Emergency contact already exists")

        # ── Allergies ──────────────────────────────────────────────────────────
        has_allergies = db.execute(
            select(Allergy).where(Allergy.patient_id == PATIENT_ID)
        ).scalars().first()
        if not has_allergies:
            allergies = [
                Allergy(
                    patient_id=PATIENT_ID,
                    allergen="Penicillin",
                    reaction_type=AllergyReactionType.DRUG,
                    reaction="Anaphylaxis — throat swelling, hypotension within minutes",
                    severity=AllergySeverity.LIFE_THREATENING,
                    notes="Patient carries EpiPen. Avoid all beta-lactam antibiotics.",
                    verified_date=date(2019, 3, 10),
                    created_by=DOCTOR_ID,
                ),
                Allergy(
                    patient_id=PATIENT_ID,
                    allergen="Sulfonamides",
                    reaction_type=AllergyReactionType.DRUG,
                    reaction="Stevens-Johnson syndrome — extensive skin blistering",
                    severity=AllergySeverity.SEVERE,
                    notes="Hospitalised for 2 weeks in 2021. Documented in discharge summary.",
                    verified_date=date(2021, 7, 22),
                    created_by=DOCTOR_ID,
                ),
                Allergy(
                    patient_id=PATIENT_ID,
                    allergen="Latex",
                    reaction_type=AllergyReactionType.CONTACT,
                    reaction="Contact dermatitis — redness, itching, hives on skin",
                    severity=AllergySeverity.MODERATE,
                    notes="Use vinyl gloves. Flag for surgical procedures.",
                    created_by=DOCTOR_ID,
                ),
                Allergy(
                    patient_id=PATIENT_ID,
                    allergen="Dust Mites",
                    reaction_type=AllergyReactionType.ENVIRONMENTAL,
                    reaction="Rhinitis, sneezing, itchy and watery eyes",
                    severity=AllergySeverity.MILD,
                    notes="Managed with antihistamines. Worsens in monsoon season.",
                    created_by=DOCTOR_ID,
                ),
            ]
            db.add_all(allergies)
            db.commit()
            print(f"✓ {len(allergies)} allergies seeded")
        else:
            print("· Allergies already exist")

        # ── Insurance ──────────────────────────────────────────────────────────
        has_insurance = db.execute(
            select(Insurance).where(Insurance.patient_id == PATIENT_ID)
        ).scalars().first()
        if not has_insurance:
            db.add(Insurance(
                patient_id=PATIENT_ID,
                provider="Star Health and Allied Insurance",
                policy_number="SH-MUM-2024-87654",
                policy_holder_name="Rajesh Kumar",
                policy_holder_relationship="Self",
                policy_expiry_date=date(2025, 12, 31),
                coverage_amount=Decimal("500000.00"),
                is_primary=True,
                is_active=True,
            ))
            db.commit()
            print("✓ Insurance seeded")
        else:
            print("· Insurance already exists")

        # ── Medical Profile ────────────────────────────────────────────────────
        has_profile = db.execute(
            select(MedicalProfile).where(MedicalProfile.patient_id == PATIENT_ID)
        ).scalars().first()
        if not has_profile:
            db.add(MedicalProfile(
                patient_id=PATIENT_ID,
                medical_conditions=["Type 2 Diabetes", "Hypertension", "Mild Dyslipidaemia"],
                current_medications="Metformin 500mg BD, Amlodipine 5mg OD, Atorvastatin 10mg OD",
                previous_surgeries="Appendectomy (2015)",
                medical_history_notes=(
                    "Father had MI at 58. No significant family history of cancer. "
                    "Patient is a non-smoker and occasional social drinker."
                ),
                lifestyle_options=["Non-Smoker", "Occasional Alcohol", "Moderate Exercise"],
            ))
            db.commit()
            print("✓ Medical profile seeded")
        else:
            print("· Medical profile already exists")

        # ── Patient Preferences ────────────────────────────────────────────────
        has_prefs = db.execute(
            select(PatientPreferences).where(PatientPreferences.patient_id == PATIENT_ID)
        ).scalars().first()
        if not has_prefs:
            db.add(PatientPreferences(
                patient_id=PATIENT_ID,
                appointment_confirmations=True,
                appointment_reminders=True,
                prescription_ready=True,
                payment_received=False,
                payment_reminders=True,
                system_updates=False,
                email_frequency="weekly",
            ))
            db.commit()
            print("✓ Patient preferences seeded")
        else:
            print("· Patient preferences already exists")

        # ── Drug Master ────────────────────────────────────────────────────────
        # Check by generic name
        from app.modules.prescription.models import DrugMaster
        existing_drugs = {
            r.generic_name
            for r in db.execute(select(DrugMaster)).scalars().all()
        }

        drug_rows = [
            DrugMaster(
                generic_name="Metformin",
                brand_names=["Glycomet", "Glucophage"],
                drug_class="Biguanide",
                dosage_forms=["Tablet 500mg", "Tablet 850mg", "Tablet 1000mg"],
                standard_dosages=["500mg BD", "850mg BD", "1000mg BD"],
                requires_prescription=True,
                is_controlled=False,
            ),
            DrugMaster(
                generic_name="Amlodipine",
                brand_names=["Norvasc", "Amlo"],
                drug_class="Calcium Channel Blocker",
                dosage_forms=["Tablet 5mg", "Tablet 10mg"],
                standard_dosages=["5mg OD", "10mg OD"],
                requires_prescription=True,
                is_controlled=False,
            ),
            DrugMaster(
                generic_name="Paracetamol",
                brand_names=["Crocin", "Dolo", "Tylenol"],
                drug_class="Analgesic / Antipyretic",
                dosage_forms=["Tablet 500mg", "Tablet 650mg", "Syrup 125mg/5ml"],
                standard_dosages=["500mg QID", "650mg TDS"],
                requires_prescription=False,
                is_controlled=False,
            ),
        ]
        added_drugs = []
        for drug in drug_rows:
            if drug.generic_name not in existing_drugs:
                db.add(drug)
                added_drugs.append(drug.generic_name)
        if added_drugs:
            db.commit()
            print(f"✓ Drugs seeded: {', '.join(added_drugs)}")
        else:
            print("· Drugs already exist")

        # ── Visits + Vitals ────────────────────────────────────────────────────
        from app.modules.visit.models import Visit, Vitals
        existing_visits = db.execute(
            select(Visit).where(Visit.patient_id == PATIENT_ID).order_by(Visit.visit_date)
        ).scalars().all()

        NUM_VISITS = 8
        if len(existing_visits) < NUM_VISITS:
            now = datetime.now(timezone.utc)
            interval_days = 60.0 / NUM_VISITS

            new_visits: list[Visit] = []
            for i in range(NUM_VISITS):
                days_ago = 60 - i * interval_days + random.uniform(-0.5, 0.5)
                visit_date = now - timedelta(days=days_ago)

                visit = Visit(
                    visit_id=uuid4(),
                    patient_id=PATIENT_ID,
                    doctor_id=DOCTOR_ID,
                    visit_date=visit_date,
                    status=VisitStatus.FINALIZED.value,
                    visit_type=VisitType.OPD.value,
                    chief_complaint="Routine follow-up",
                    notes="Patient reports no new complaints.",
                    finalized_at=visit_date,
                    finalized_by=DOCTOR_ID,
                )
                db.add(visit)
                db.flush()

                systolic  = int(jitter(128, 20, 0))
                diastolic = int(jitter(82, 14, 0))
                weight    = Decimal(str(jitter(72.4, 1.5)))
                height    = Decimal("172.0")
                bmi_val   = float(weight) / ((float(height) / 100) ** 2)

                db.add(Vitals(
                    vital_id=uuid4(),
                    visit_id=visit.visit_id,
                    blood_pressure_systolic=systolic,
                    blood_pressure_diastolic=diastolic,
                    heart_rate=int(jitter(76, 16, 0)),
                    respiratory_rate=int(jitter(16, 4, 0)),
                    temperature=Decimal(str(jitter(37.0, 0.6))),
                    temperature_unit=TemperatureUnit.CELSIUS.value,
                    oxygen_saturation=int(jitter(97.5, 2.0, 0)),
                    weight=weight,
                    weight_unit=WeightUnit.KG.value,
                    height=height,
                    height_unit=HeightUnit.CM.value,
                    bmi=Decimal(str(round(bmi_val, 1))),
                    blood_sugar=Decimal(str(jitter(105, 25, 1))),
                    recorded_by=DOCTOR_ID,
                ))
                new_visits.append(visit)

            db.commit()
            print(f"✓ {NUM_VISITS} visits + vitals seeded")

            # Use the most recent visit for the prescription
            latest_visit = new_visits[-1]
        else:
            print(f"· Visits already exist ({len(existing_visits)} found)")
            latest_visit = existing_visits[-1]

        # ── Prescription (on latest visit) ────────────────────────────────────
        from app.modules.prescription.models import Prescription, Medication
        # Check if any prescription exists for this patient (across all their visits)
        has_prescription = db.execute(
            select(Prescription)
            .join(Visit, Prescription.visit_id == Visit.visit_id)
            .where(Visit.patient_id == PATIENT_ID)
        ).scalars().first()

        if not has_prescription:
            rx = Prescription(
                visit_id=latest_visit.visit_id,
                prescribed_by=DOCTOR_ID,
                status=PrescriptionStatus.ACTIVE.value,
                valid_until=date.today() + timedelta(days=30),
                notes="Continue existing regimen. Review after 4 weeks.",
            )
            db.add(rx)
            db.flush()

            db.add_all([
                Medication(
                    prescription_id=rx.prescription_id,
                    name="Metformin",
                    dosage="500mg",
                    frequency="Twice daily (BD)",
                    route="Oral",
                    duration="30 days",
                    quantity=60,
                    refills_allowed=2,
                    instructions="Take after meals. Monitor blood sugar weekly.",
                ),
                Medication(
                    prescription_id=rx.prescription_id,
                    name="Amlodipine",
                    dosage="5mg",
                    frequency="Once daily (OD)",
                    route="Oral",
                    duration="30 days",
                    quantity=30,
                    refills_allowed=2,
                    instructions="Take in the morning. Monitor BP every 3 days.",
                ),
            ])
            db.commit()
            print("✓ Prescription + medications seeded")
        else:
            print("· Prescription already exists")

        # ── Patient 2: Priya Sharma ───────────────────────────────────────────
        if not db.get(Patient, PATIENT2_ID):
            db.add(Patient(
                patient_id=PATIENT2_ID,
                clinic_id=CLINIC_ID,
                created_by=DOCTOR_ID,
                first_name="Priya",
                last_name="Sharma",
                date_of_birth=date(1995, 9, 3),
                gender=Gender.FEMALE,
                blood_group="O+",
                marital_status="Single",
                occupation="Teacher",
                contact_number="+919988776655",
            ))
            db.commit()
            print("✓ Patient 2 (Priya Sharma) seeded")
        else:
            print("· Patient 2 already exists")

        # Patient 2 contact
        has_p2_contact = db.execute(
            select(PatientContact).where(PatientContact.patient_id == PATIENT2_ID)
        ).scalars().first()
        if not has_p2_contact:
            aadhar2 = str(PATIENT2_ID).replace("-", "")[-12:]
            db.add(PatientContact(
                patient_id=PATIENT2_ID,
                contact_number="+919988776655",
                email="priya.sharma@example.com",
                aadhar_number=aadhar2,
            ))
            db.commit()
            print("✓ Patient 2 contact seeded")
        else:
            print("· Patient 2 contact already exists")

        # Patient 2 medical profile
        has_p2_profile = db.execute(
            select(MedicalProfile).where(MedicalProfile.patient_id == PATIENT2_ID)
        ).scalars().first()
        if not has_p2_profile:
            db.add(MedicalProfile(
                patient_id=PATIENT2_ID,
                medical_conditions=["Migraine", "Iron Deficiency Anaemia"],
                current_medications="Sumatriptan 50mg PRN, Ferrous Sulphate 200mg OD",
                lifestyle_options=["Non-Smoker", "Non-Drinker", "Regular Exercise"],
            ))
            db.commit()
            print("✓ Patient 2 medical profile seeded")
        else:
            print("· Patient 2 medical profile already exists")

        # Patient 2 visits + vitals (12 visits over 90 days — denser trend data)
        existing_p2_visits = db.execute(
            select(Visit).where(Visit.patient_id == PATIENT2_ID).order_by(Visit.visit_date)
        ).scalars().all()

        NUM_P2_VISITS = 12
        if len(existing_p2_visits) < NUM_P2_VISITS:
            now = datetime.now(timezone.utc)
            interval_days = 90.0 / NUM_P2_VISITS

            for i in range(NUM_P2_VISITS):
                days_ago = 90 - i * interval_days + random.uniform(-0.5, 0.5)
                visit_date = now - timedelta(days=days_ago)

                visit2 = Visit(
                    visit_id=uuid4(),
                    patient_id=PATIENT2_ID,
                    doctor_id=DOCTOR_ID,
                    visit_date=visit_date,
                    status=VisitStatus.FINALIZED.value,
                    visit_type=VisitType.OPD.value,
                    chief_complaint="Migraine follow-up" if i % 3 == 0 else "Routine follow-up",
                    notes="Patient reports improvement.",
                    finalized_at=visit_date,
                    finalized_by=DOCTOR_ID,
                )
                db.add(visit2)
                db.flush()

                systolic2  = int(jitter(112, 14, 0))   # younger, lower BP
                diastolic2 = int(jitter(72, 10, 0))
                weight2    = Decimal(str(jitter(58.0, 1.5)))
                height2    = Decimal("163.0")
                bmi_val2   = float(weight2) / ((float(height2) / 100) ** 2)

                db.add(Vitals(
                    vital_id=uuid4(),
                    visit_id=visit2.visit_id,
                    blood_pressure_systolic=systolic2,
                    blood_pressure_diastolic=diastolic2,
                    heart_rate=int(jitter(74, 14, 0)),
                    respiratory_rate=int(jitter(15, 3, 0)),
                    temperature=Decimal(str(jitter(36.8, 0.5))),
                    temperature_unit=TemperatureUnit.CELSIUS.value,
                    oxygen_saturation=int(jitter(98.5, 1.5, 0)),
                    weight=weight2,
                    weight_unit=WeightUnit.KG.value,
                    height=height2,
                    height_unit=HeightUnit.CM.value,
                    bmi=Decimal(str(round(bmi_val2, 1))),
                    blood_sugar=Decimal(str(jitter(88, 18, 1))),
                    recorded_by=DOCTOR_ID,
                ))

            db.commit()
            print(f"✓ {NUM_P2_VISITS} visits + vitals seeded for Priya Sharma")
        else:
            print(f"· Patient 2 visits already exist ({len(existing_p2_visits)} found)")

        # ── Summary ───────────────────────────────────────────────────────────
        print()
        print("─" * 50)
        print(f"  Patient 1  : {PATIENT_ID}  (Rajesh Kumar)")
        print(f"  Patient 2  : {PATIENT2_ID}  (Priya Sharma)")
        print(f"  Doctor ID  : {DOCTOR_ID}")
        print(f"  Clinic ID  : {CLINIC_ID}")
        print()
        print("  Frontend URLs:")
        print(f"    Patients list       →  /patients")
        print(f"    Patient 1 detail    →  /patients/{PATIENT_ID}")
        print(f"    Patient 2 detail    →  /patients/{PATIENT2_ID}")
        print(f"    Vitals trend (P1)   →  /vitals/trend?patient_id={PATIENT_ID}")
        print(f"    Vitals trend (P2)   →  /vitals/trend?patient_id={PATIENT2_ID}")
        print(f"    Start visit         →  /start-visit")
        print("─" * 50)

    except Exception as e:
        db.rollback()
        print(f"\n✗ Error: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed dev DB with demo data.")
    parser.add_argument("--clinic-id",   default=str(DEFAULT_CLINIC_ID),   help="Target clinic UUID")
    parser.add_argument("--doctor-id",   default=str(DEFAULT_DOCTOR_ID),   help="Target doctor UUID")
    parser.add_argument("--patient-id",  default=str(DEFAULT_PATIENT_ID),  help="Patient 1 UUID")
    parser.add_argument("--patient2-id", default=str(DEFAULT_PATIENT2_ID), help="Patient 2 UUID (Priya Sharma)")
    args = parser.parse_args()
    seed(
        clinic_id=UUID(args.clinic_id),
        doctor_id=UUID(args.doctor_id),
        patient_id=UUID(args.patient_id),
        patient2_id=UUID(args.patient2_id),
    )
