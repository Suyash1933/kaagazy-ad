"""Unit tests for visit and vitals schema validation."""

from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.modules.patient.schemas import (
    HeightUnit,
    TemperatureUnit,
    VitalsCreate,
    VitalsResponse,
    VitalsUpdate,
    VisitCreate,
    VisitResponse,
    VisitStatus,
    VisitUpdate,
    WeightUnit,
)


# ═══════════════════════════════════════════════════════════════════════════════
# VISIT STATUS ENUM
# ═══════════════════════════════════════════════════════════════════════════════


class TestVisitStatusEnum:
    def test_valid_statuses(self):
        assert VisitStatus.DRAFT.value == "Draft"
        assert VisitStatus.FINALIZED.value == "Finalized"
        assert VisitStatus.CANCELLED.value == "Cancelled"

    def test_invalid_status(self):
        with pytest.raises(ValueError):
            VisitStatus("Pending")


# ═══════════════════════════════════════════════════════════════════════════════
# VISIT CREATE SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════


class TestVisitCreateSchema:
    def test_valid_minimal(self):
        visit = VisitCreate(
            patient_id=uuid4(),
            doctor_id=uuid4(),
            visit_date=datetime(2026, 2, 14, 10, 30),
        )
        assert visit.status == VisitStatus.DRAFT
        assert visit.ai_generated is False
        assert visit.chief_complaint is None

    def test_valid_full(self):
        visit = VisitCreate(
            patient_id=uuid4(),
            doctor_id=uuid4(),
            visit_date=datetime(2026, 2, 14, 10, 30),
            status=VisitStatus.FINALIZED,
            chief_complaint="Persistent cough for 2 weeks",
            history_present_illness="Patient reports dry cough starting 14 days ago",
            physical_examination="Lungs clear, no wheezing",
            assessment="Acute bronchitis",
            plan="Rest, fluids, follow up in 1 week",
            note_soap="S: Cough x2wk. O: Lungs clear. A: Bronchitis. P: Supportive.",
            ai_generated=True,
            follow_up_date=date(2026, 2, 21),
        )
        assert visit.chief_complaint == "Persistent cough for 2 weeks"
        assert visit.ai_generated is True
        assert visit.follow_up_date == date(2026, 2, 21)

    def test_missing_patient_id(self):
        with pytest.raises(ValidationError) as exc:
            VisitCreate(
                doctor_id=uuid4(),
                visit_date=datetime(2026, 2, 14, 10, 30),
            )
        assert "patient_id" in str(exc.value)

    def test_missing_doctor_id(self):
        with pytest.raises(ValidationError) as exc:
            VisitCreate(
                patient_id=uuid4(),
                visit_date=datetime(2026, 2, 14, 10, 30),
            )
        assert "doctor_id" in str(exc.value)

    def test_missing_visit_date(self):
        with pytest.raises(ValidationError) as exc:
            VisitCreate(
                patient_id=uuid4(),
                doctor_id=uuid4(),
            )
        assert "visit_date" in str(exc.value)

    def test_invalid_status(self):
        with pytest.raises(ValidationError):
            VisitCreate(
                patient_id=uuid4(),
                doctor_id=uuid4(),
                visit_date=datetime(2026, 2, 14, 10, 30),
                status="Pending",
            )

    def test_default_status_is_draft(self):
        visit = VisitCreate(
            patient_id=uuid4(),
            doctor_id=uuid4(),
            visit_date=datetime(2026, 2, 14, 10, 30),
        )
        assert visit.status == VisitStatus.DRAFT


# ═══════════════════════════════════════════════════════════════════════════════
# VISIT UPDATE SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════


class TestVisitUpdateSchema:
    def test_empty_update(self):
        update = VisitUpdate()
        assert update.status is None
        assert update.chief_complaint is None

    def test_partial_update(self):
        update = VisitUpdate(
            status=VisitStatus.FINALIZED,
            assessment="Updated diagnosis",
        )
        assert update.status == VisitStatus.FINALIZED
        assert update.assessment == "Updated diagnosis"
        assert update.chief_complaint is None

    def test_update_soap_fields(self):
        update = VisitUpdate(
            chief_complaint="Headache",
            history_present_illness="3-day history of frontal headache",
            physical_examination="Neurological exam normal",
            assessment="Tension headache",
            plan="Ibuprofen PRN, stress management",
            note_soap="S: HA x3d. O: Neuro WNL. A: Tension HA. P: NSAIDs.",
        )
        assert update.note_soap is not None

    def test_update_ai_generated(self):
        update = VisitUpdate(ai_generated=True)
        assert update.ai_generated is True

    def test_update_follow_up_date(self):
        update = VisitUpdate(follow_up_date=date(2026, 3, 1))
        assert update.follow_up_date == date(2026, 3, 1)


# ═══════════════════════════════════════════════════════════════════════════════
# VISIT RESPONSE SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════


class TestVisitResponseSchema:
    def test_response_all_fields(self):
        now = datetime.now()
        response = VisitResponse(
            visit_id=uuid4(),
            patient_id=uuid4(),
            doctor_id=uuid4(),
            visit_date=now,
            status=VisitStatus.FINALIZED,
            chief_complaint="Fever",
            created_at=now,
            updated_at=now,
            finalized_at=now,
            finalized_by=uuid4(),
        )
        assert response.status == VisitStatus.FINALIZED
        assert response.finalized_at is not None
        assert response.finalized_by is not None

    def test_response_minimal(self):
        now = datetime.now()
        response = VisitResponse(
            visit_id=uuid4(),
            patient_id=uuid4(),
            doctor_id=uuid4(),
            visit_date=now,
            status=VisitStatus.DRAFT,
            created_at=now,
            updated_at=now,
        )
        assert response.chief_complaint is None
        assert response.finalized_at is None
        assert response.finalized_by is None
        assert response.ai_generated is False


# ═══════════════════════════════════════════════════════════════════════════════
# VITALS ENUMS
# ═══════════════════════════════════════════════════════════════════════════════


class TestVitalsEnums:
    def test_temperature_unit_values(self):
        assert TemperatureUnit.CELSIUS.value == "Celsius"
        assert TemperatureUnit.FAHRENHEIT.value == "Fahrenheit"

    def test_weight_unit_values(self):
        assert WeightUnit.KG.value == "kg"
        assert WeightUnit.LBS.value == "lbs"

    def test_height_unit_values(self):
        assert HeightUnit.CM.value == "cm"
        assert HeightUnit.INCHES.value == "inches"

    def test_invalid_enum_values(self):
        with pytest.raises(ValueError):
            TemperatureUnit("Kelvin")
        with pytest.raises(ValueError):
            WeightUnit("stones")
        with pytest.raises(ValueError):
            HeightUnit("feet")


# ═══════════════════════════════════════════════════════════════════════════════
# VITALS CREATE SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════


class TestVitalsCreateSchema:
    def test_valid_minimal(self):
        vitals = VitalsCreate(visit_id=uuid4())
        assert vitals.blood_pressure_systolic is None
        assert vitals.heart_rate is None

    def test_valid_full(self):
        vitals = VitalsCreate(
            visit_id=uuid4(),
            blood_pressure_systolic=120,
            blood_pressure_diastolic=80,
            heart_rate=72,
            respiratory_rate=16,
            temperature=Decimal("98.6"),
            temperature_unit=TemperatureUnit.FAHRENHEIT,
            oxygen_saturation=98,
            weight=Decimal("70.50"),
            weight_unit=WeightUnit.KG,
            height=Decimal("175.00"),
            height_unit=HeightUnit.CM,
            notes="Patient appears well",
        )
        assert vitals.blood_pressure_systolic == 120
        assert vitals.temperature == Decimal("98.6")
        assert vitals.weight_unit == WeightUnit.KG
        assert vitals.height_unit == HeightUnit.CM

    def test_missing_visit_id(self):
        with pytest.raises(ValidationError) as exc:
            VitalsCreate()
        assert "visit_id" in str(exc.value)

    def test_invalid_temperature_unit(self):
        with pytest.raises(ValidationError):
            VitalsCreate(
                visit_id=uuid4(),
                temperature=Decimal("37.0"),
                temperature_unit="Kelvin",
            )

    def test_invalid_weight_unit(self):
        with pytest.raises(ValidationError):
            VitalsCreate(
                visit_id=uuid4(),
                weight=Decimal("70.0"),
                weight_unit="stones",
            )


# ═══════════════════════════════════════════════════════════════════════════════
# VITALS UPDATE SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════


class TestVitalsUpdateSchema:
    def test_empty_update(self):
        update = VitalsUpdate()
        assert update.heart_rate is None
        assert update.temperature is None

    def test_partial_update(self):
        update = VitalsUpdate(
            blood_pressure_systolic=130,
            blood_pressure_diastolic=85,
            notes="BP slightly elevated",
        )
        assert update.blood_pressure_systolic == 130
        assert update.heart_rate is None

    def test_update_units(self):
        update = VitalsUpdate(
            temperature=Decimal("37.2"),
            temperature_unit=TemperatureUnit.CELSIUS,
            weight=Decimal("154.00"),
            weight_unit=WeightUnit.LBS,
        )
        assert update.temperature_unit == TemperatureUnit.CELSIUS
        assert update.weight_unit == WeightUnit.LBS


# ═══════════════════════════════════════════════════════════════════════════════
# VITALS RESPONSE SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════


class TestVitalsResponseSchema:
    def test_response_all_fields(self):
        now = datetime.now()
        response = VitalsResponse(
            vital_id=uuid4(),
            visit_id=uuid4(),
            blood_pressure_systolic=120,
            blood_pressure_diastolic=80,
            heart_rate=72,
            respiratory_rate=16,
            temperature=Decimal("98.6"),
            temperature_unit=TemperatureUnit.FAHRENHEIT,
            oxygen_saturation=98,
            weight=Decimal("70.50"),
            weight_unit=WeightUnit.KG,
            height=Decimal("175.00"),
            height_unit=HeightUnit.CM,
            bmi=Decimal("23.0"),
            recorded_at=now,
            recorded_by=uuid4(),
            notes="All vitals normal",
        )
        assert response.bmi == Decimal("23.0")
        assert response.recorded_by is not None

    def test_response_minimal(self):
        now = datetime.now()
        response = VitalsResponse(
            vital_id=uuid4(),
            visit_id=uuid4(),
            recorded_at=now,
        )
        assert response.blood_pressure_systolic is None
        assert response.bmi is None
        assert response.recorded_by is None
        assert response.notes is None
