#!/usr/bin/env python3
"""Seed 30 visits with realistic vitals for Rajesh Kumar (demo trend data).

Usage:
    cd kaagazy-backend
    python scripts/seed_vitals.py
"""

import sys
import os
import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4, UUID

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.db import SessionLocal, Base, engine

# Import models so Base.metadata knows about all tables
from app.core import audit as _a  # noqa
from app.core import compliance_audit as _ca  # noqa
from app.modules.visit import models as _vm  # noqa
from app.modules.prescription import models as _pm  # noqa
from app.modules.soap_note import models as _sm  # noqa

from app.modules.visit.models import Visit, Vitals
from app.modules.visit.schemas import VisitStatus, VisitType, TemperatureUnit, WeightUnit, HeightUnit

PATIENT_ID = UUID("44444444-4444-4444-4444-444444444444")
DOCTOR_ID  = UUID("11111111-1111-1111-1111-111111111111")

NUM_VISITS = 30   # spread over past 90 days


def jitter(base: float, spread: float, decimals: int = 1) -> float:
    val = base + (random.random() - 0.5) * spread
    return round(val, decimals)


def seed_vitals() -> None:
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        # Spread visits evenly over 90 days, oldest first
        interval_days = 90.0 / NUM_VISITS

        added = 0
        for i in range(NUM_VISITS):
            days_ago = 90 - i * interval_days + random.uniform(-1, 1)
            visit_date = now - timedelta(days=days_ago)

            visit = Visit(
                visit_id=uuid4(),
                patient_id=PATIENT_ID,
                doctor_id=DOCTOR_ID,
                visit_date=visit_date,
                status=VisitStatus.FINALIZED.value,
                visit_type=VisitType.OPD.value,
                chief_complaint="Routine follow-up",
                finalized_at=visit_date,
                finalized_by=DOCTOR_ID,
            )
            db.add(visit)
            db.flush()  # get visit_id

            # Realistic vitals with mild jitter; occasional slightly high values
            systolic  = int(jitter(128, 20, 0))
            diastolic = int(jitter(82,  14, 0))
            weight    = Decimal(str(jitter(72.4, 2.0)))
            height    = Decimal("172.0")
            bmi_val   = float(weight) / ((float(height) / 100) ** 2)

            vitals = Vitals(
                vital_id=uuid4(),
                visit_id=visit.visit_id,
                blood_pressure_systolic=systolic,
                blood_pressure_diastolic=diastolic,
                heart_rate=int(jitter(78, 18, 0)),
                respiratory_rate=int(jitter(16, 4, 0)),
                temperature=Decimal(str(jitter(37.1, 0.8))),
                temperature_unit=TemperatureUnit.CELSIUS.value,
                oxygen_saturation=int(jitter(97.5, 2.5, 0)),
                weight=weight,
                weight_unit=WeightUnit.KG.value,
                height=height,
                height_unit=HeightUnit.CM.value,
                bmi=Decimal(str(round(bmi_val, 1))),
                blood_sugar=Decimal(str(jitter(98, 22, 1))),
                recorded_by=DOCTOR_ID,
            )
            db.add(vitals)
            added += 1

        db.commit()
        print(f"✓ Seeded {added} visits with vitals for patient {PATIENT_ID}")

    except Exception as e:
        db.rollback()
        print(f"✗ Error: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_vitals()
