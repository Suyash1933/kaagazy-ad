"""Tests for vitals endpoints and clinical-warnings helper.

Endpoints covered:
  POST  /api/v1/visits/{visit_id}/vitals   — record/upsert vitals
  GET   /api/v1/patients/{patient_id}/vitals/trend  — trend (last N readings)

Unit tests:
  _check_clinical_warnings  — threshold logic
"""

from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import CurrentUser, get_current_user
from app.core.db import get_db
from app.main import app
from app.modules.visit.service import _check_clinical_warnings
from tests.conftest import MOCK_USER_ID, _create_patient, TEST_CLINIC_A_ID


# ─── Doctor-role client (needed for visit creation + finalize) ────────────────


@pytest.fixture
def doctor_client(db_session, seed_mock_doctor):
    def _override_db():
        yield db_session

    def _override_doctor():
        return CurrentUser(user_id=MOCK_USER_ID, email="doctor@test.com", role="Doctor", clinic_id=TEST_CLINIC_A_ID)

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_current_user] = _override_doctor
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ─── Helpers ──────────────────────────────────────────────────────────────────


def _create_visit(dc, patient_id: str) -> str:
    resp = dc.post("/api/v1/visits", json={
        "patient_id": patient_id,
        "doctor_id": str(MOCK_USER_ID),
        "visit_date": "2026-02-14T10:30:00Z",
    })
    assert resp.status_code == 201, resp.json()
    return resp.json()["data"]["visit"]["visit_id"]


def _post_vitals(dc, visit_id: str, payload: dict) -> dict:
    return dc.post(f"/api/v1/visits/{visit_id}/vitals", json=payload)


# ─── Fake vitals stand-in for unit tests ──────────────────────────────────────


class FakeVitals:
    def __init__(self, **kwargs):
        defaults = {
            "blood_pressure_systolic": None,
            "blood_pressure_diastolic": None,
            "heart_rate": None,
            "temperature": None,
            "temperature_unit": None,
            "oxygen_saturation": None,
            "blood_sugar": None,
        }
        defaults.update(kwargs)
        for k, v in defaults.items():
            setattr(self, k, v)


# ═════════════════════════════════════════════════════════════════════════════
# Unit: _check_clinical_warnings
# ═════════════════════════════════════════════════════════════════════════════


class TestCheckClinicalWarnings:
    def test_all_normal_returns_no_warnings(self):
        v = FakeVitals(
            blood_pressure_systolic=120,
            blood_pressure_diastolic=80,
            heart_rate=72,
            temperature=Decimal("37.0"),
            oxygen_saturation=98,
            blood_sugar=Decimal("95"),
        )
        assert _check_clinical_warnings(v) == []

    # ── Blood pressure ───────────────────────────────────────────────────
    def test_systolic_hypertensive_crisis_is_critical(self):
        v = FakeVitals(blood_pressure_systolic=185)
        warns = _check_clinical_warnings(v)
        assert any(w.field == "blood_pressure_systolic" and w.severity == "critical" for w in warns)

    def test_systolic_stage2_hypertension_is_warning(self):
        v = FakeVitals(blood_pressure_systolic=150)
        warns = _check_clinical_warnings(v)
        assert any(w.field == "blood_pressure_systolic" and w.severity == "warning" for w in warns)

    def test_systolic_low_is_warning(self):
        v = FakeVitals(blood_pressure_systolic=85)
        warns = _check_clinical_warnings(v)
        assert any(w.field == "blood_pressure_systolic" and w.severity == "warning" for w in warns)

    def test_diastolic_crisis_is_critical(self):
        v = FakeVitals(blood_pressure_diastolic=125)
        warns = _check_clinical_warnings(v)
        assert any(w.field == "blood_pressure_diastolic" and w.severity == "critical" for w in warns)

    def test_diastolic_elevated_is_warning(self):
        v = FakeVitals(blood_pressure_diastolic=95)
        warns = _check_clinical_warnings(v)
        assert any(w.field == "blood_pressure_diastolic" and w.severity == "warning" for w in warns)

    def test_diastolic_low_is_warning(self):
        v = FakeVitals(blood_pressure_diastolic=55)
        warns = _check_clinical_warnings(v)
        assert any(w.field == "blood_pressure_diastolic" and w.severity == "warning" for w in warns)

    # ── Heart rate ───────────────────────────────────────────────────────
    def test_tachycardia_is_warning(self):
        v = FakeVitals(heart_rate=125)
        warns = _check_clinical_warnings(v)
        assert any(w.field == "heart_rate" for w in warns)

    def test_bradycardia_is_warning(self):
        v = FakeVitals(heart_rate=45)
        warns = _check_clinical_warnings(v)
        assert any(w.field == "heart_rate" for w in warns)

    def test_normal_heart_rate_no_warning(self):
        v = FakeVitals(heart_rate=75)
        assert _check_clinical_warnings(v) == []

    # ── Temperature ──────────────────────────────────────────────────────
    def test_high_fever_critical(self):
        v = FakeVitals(temperature=Decimal("40.0"))
        warns = _check_clinical_warnings(v)
        assert any(w.field == "temperature" and w.severity == "critical" for w in warns)

    def test_fever_is_warning(self):
        v = FakeVitals(temperature=Decimal("38.5"))
        warns = _check_clinical_warnings(v)
        assert any(w.field == "temperature" and w.severity == "warning" for w in warns)

    def test_hypothermia_is_warning(self):
        v = FakeVitals(temperature=Decimal("35.5"))
        warns = _check_clinical_warnings(v)
        assert any(w.field == "temperature" for w in warns)

    # ── SpO2 ─────────────────────────────────────────────────────────────
    def test_severe_hypoxia_is_critical(self):
        v = FakeVitals(oxygen_saturation=88)
        warns = _check_clinical_warnings(v)
        assert any(w.field == "oxygen_saturation" and w.severity == "critical" for w in warns)

    def test_mild_hypoxia_is_warning(self):
        v = FakeVitals(oxygen_saturation=93)
        warns = _check_clinical_warnings(v)
        assert any(w.field == "oxygen_saturation" and w.severity == "warning" for w in warns)

    def test_normal_spo2_no_warning(self):
        v = FakeVitals(oxygen_saturation=98)
        assert _check_clinical_warnings(v) == []

    # ── Blood sugar ──────────────────────────────────────────────────────
    def test_severe_hyperglycemia_critical(self):
        v = FakeVitals(blood_sugar=Decimal("420"))
        warns = _check_clinical_warnings(v)
        assert any(w.field == "blood_sugar" and w.severity == "critical" for w in warns)

    def test_moderate_hyperglycemia_warning(self):
        v = FakeVitals(blood_sugar=Decimal("300"))
        warns = _check_clinical_warnings(v)
        assert any(w.field == "blood_sugar" and w.severity == "warning" for w in warns)

    def test_hypoglycemia_warning(self):
        v = FakeVitals(blood_sugar=Decimal("60"))
        warns = _check_clinical_warnings(v)
        assert any(w.field == "blood_sugar" for w in warns)

    def test_none_fields_produce_no_warnings(self):
        v = FakeVitals()  # all None
        assert _check_clinical_warnings(v) == []

    def test_warning_has_field_value_message_severity(self):
        v = FakeVitals(heart_rate=130)
        warns = _check_clinical_warnings(v)
        assert len(warns) >= 1
        w = warns[0]
        assert hasattr(w, "field")
        assert hasattr(w, "value")
        assert hasattr(w, "message")
        assert hasattr(w, "severity")
        assert w.severity in ("warning", "critical")


# ═════════════════════════════════════════════════════════════════════════════
# POST /api/v1/visits/{visit_id}/vitals
# ═════════════════════════════════════════════════════════════════════════════


class TestRecordVitals:
    def test_200_records_basic_vitals(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        resp = _post_vitals(doctor_client, vid, {
            "blood_pressure_systolic": 120,
            "blood_pressure_diastolic": 80,
            "heart_rate": 72,
        })
        assert resp.status_code == 200
        vitals = resp.json()["data"]["vitals"]
        assert vitals["blood_pressure_systolic"] == 120
        assert vitals["heart_rate"] == 72

    def test_bmi_auto_calculated_kg_cm(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        resp = _post_vitals(doctor_client, vid, {
            "weight": "70.0",
            "weight_unit": "kg",
            "height": "175.0",
            "height_unit": "cm",
        })
        assert resp.status_code == 200
        bmi = float(resp.json()["data"]["vitals"]["bmi"])
        assert 22.0 < bmi < 24.0

    def test_bmi_auto_calculated_lbs_inches(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        resp = _post_vitals(doctor_client, vid, {
            "weight": "154.0",
            "weight_unit": "lbs",
            "height": "67.0",
            "height_unit": "inches",
        })
        assert resp.status_code == 200
        bmi = float(resp.json()["data"]["vitals"]["bmi"])
        assert 22.0 < bmi < 26.0

    def test_no_weight_height_bmi_is_null(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        resp = _post_vitals(doctor_client, vid, {"heart_rate": 72})
        assert resp.status_code == 200
        assert resp.json()["data"]["vitals"]["bmi"] is None

    def test_blood_sugar_stored(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        resp = _post_vitals(doctor_client, vid, {"blood_sugar": "110.5"})
        assert resp.status_code == 200
        assert float(resp.json()["data"]["vitals"]["blood_sugar"]) == 110.5

    def test_normal_vitals_returns_empty_warnings(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        resp = _post_vitals(doctor_client, vid, {
            "blood_pressure_systolic": 120,
            "blood_pressure_diastolic": 80,
            "heart_rate": 72,
            "oxygen_saturation": 98,
        })
        assert resp.status_code == 200
        assert resp.json()["data"]["warnings"] == []

    def test_critical_bp_returns_warning(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        resp = _post_vitals(doctor_client, vid, {
            "blood_pressure_systolic": 185,
            "blood_pressure_diastolic": 125,
        })
        assert resp.status_code == 200
        warnings = resp.json()["data"]["warnings"]
        assert len(warnings) >= 1
        assert any(w["severity"] == "critical" for w in warnings)

    def test_low_spo2_returns_critical_warning(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        resp = _post_vitals(doctor_client, vid, {"oxygen_saturation": 85})
        assert resp.status_code == 200
        warnings = resp.json()["data"]["warnings"]
        assert any(w["field"] == "oxygen_saturation" and w["severity"] == "critical" for w in warnings)

    def test_out_of_range_values_flagged_not_blocked(self, doctor_client):
        """Clinical warnings must not prevent recording — 200, not 422."""
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        resp = _post_vitals(doctor_client, vid, {
            "blood_pressure_systolic": 200,
            "heart_rate": 140,
            "oxygen_saturation": 88,
        })
        assert resp.status_code == 200
        assert len(resp.json()["data"]["warnings"]) >= 2

    def test_upsert_updates_existing_vitals(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        _post_vitals(doctor_client, vid, {"heart_rate": 72})
        resp2 = _post_vitals(doctor_client, vid, {"heart_rate": 90})
        assert resp2.status_code == 200
        assert resp2.json()["data"]["vitals"]["heart_rate"] == 90

    def test_upsert_same_vital_id_not_duplicated(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        r1 = _post_vitals(doctor_client, vid, {"heart_rate": 72})
        r2 = _post_vitals(doctor_client, vid, {"heart_rate": 80})
        vid1 = r1.json()["data"]["vitals"]["vital_id"]
        vid2 = r2.json()["data"]["vitals"]["vital_id"]
        assert vid1 == vid2  # same record updated, not a new row

    def test_404_unknown_visit(self, doctor_client):
        resp = _post_vitals(doctor_client, str(uuid4()), {"heart_rate": 72})
        assert resp.status_code == 404

    def test_422_spo2_above_100_rejected(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        resp = _post_vitals(doctor_client, vid, {"oxygen_saturation": 150})
        assert resp.status_code == 422

    def test_422_heart_rate_above_300_rejected(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        resp = _post_vitals(doctor_client, vid, {"heart_rate": 999})
        assert resp.status_code == 422

    def test_422_bp_systolic_above_400_rejected(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        resp = _post_vitals(doctor_client, vid, {"blood_pressure_systolic": 500})
        assert resp.status_code == 422

    def test_response_contains_vital_id(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        resp = _post_vitals(doctor_client, vid, {"heart_rate": 72})
        assert "vital_id" in resp.json()["data"]["vitals"]

    def test_temperature_and_unit_stored(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        resp = _post_vitals(doctor_client, vid, {
            "temperature": "37.5",
            "temperature_unit": "Celsius",
        })
        assert resp.status_code == 200
        v = resp.json()["data"]["vitals"]
        assert float(v["temperature"]) == 37.5
        assert v["temperature_unit"] == "Celsius"


# ═════════════════════════════════════════════════════════════════════════════
# GET /api/v1/patients/{patient_id}/vitals/trend
# ═════════════════════════════════════════════════════════════════════════════


class TestVitalsTrend:
    def test_200_empty_when_no_vitals(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = doctor_client.get(f"/api/v1/patients/{pid}/vitals/trend")
        assert resp.status_code == 200
        assert resp.json()["data"] == []

    def test_returns_vitals_for_patient(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        _post_vitals(doctor_client, vid, {"heart_rate": 72})
        resp = doctor_client.get(f"/api/v1/patients/{pid}/vitals/trend")
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert len(data) == 1
        assert data[0]["heart_rate"] == 72

    def test_response_includes_visit_date(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _create_visit(doctor_client, pid)
        _post_vitals(doctor_client, vid, {"heart_rate": 72})
        resp = doctor_client.get(f"/api/v1/patients/{pid}/vitals/trend")
        data = resp.json()["data"]
        assert "visit_date" in data[0]
        assert data[0]["visit_date"] is not None

    def test_default_limit_returns_up_to_12(self, doctor_client):
        pid = _create_patient(doctor_client)
        for i in range(15):
            vid = _create_visit(doctor_client, pid)
            _post_vitals(doctor_client, vid, {"heart_rate": 60 + i})
        resp = doctor_client.get(f"/api/v1/patients/{pid}/vitals/trend")
        assert resp.status_code == 200
        assert len(resp.json()["data"]) == 12

    def test_custom_limit_respected(self, doctor_client):
        pid = _create_patient(doctor_client)
        for i in range(5):
            vid = _create_visit(doctor_client, pid)
            _post_vitals(doctor_client, vid, {"heart_rate": 60 + i})
        resp = doctor_client.get(f"/api/v1/patients/{pid}/vitals/trend?limit=3")
        assert len(resp.json()["data"]) == 3

    def test_limit_max_100_enforced(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = doctor_client.get(f"/api/v1/patients/{pid}/vitals/trend?limit=200")
        assert resp.status_code == 422

    def test_limit_min_1_enforced(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = doctor_client.get(f"/api/v1/patients/{pid}/vitals/trend?limit=0")
        assert resp.status_code == 422

    def test_results_ordered_oldest_first(self, doctor_client):
        pid = _create_patient(doctor_client)
        dates = ["2026-01-01T10:00:00Z", "2026-03-01T10:00:00Z", "2026-02-01T10:00:00Z"]
        for d in dates:
            resp = doctor_client.post("/api/v1/visits", json={
                "patient_id": pid,
                "doctor_id": str(MOCK_USER_ID),
                "visit_date": d,
            })
            vid = resp.json()["data"]["visit"]["visit_id"]
            _post_vitals(doctor_client, vid, {"heart_rate": 72})

        resp = doctor_client.get(f"/api/v1/patients/{pid}/vitals/trend")
        visit_dates = [pt["visit_date"] for pt in resp.json()["data"]]
        assert visit_dates == sorted(visit_dates)

    def test_visits_without_vitals_excluded(self, doctor_client):
        pid = _create_patient(doctor_client)
        # Create 2 visits: only 1 gets vitals
        vid1 = _create_visit(doctor_client, pid)
        _create_visit(doctor_client, pid)  # no vitals
        _post_vitals(doctor_client, vid1, {"heart_rate": 72})

        resp = doctor_client.get(f"/api/v1/patients/{pid}/vitals/trend")
        assert len(resp.json()["data"]) == 1

    def test_vitals_not_mixed_between_patients(self, doctor_client):
        pid_a = _create_patient(doctor_client)
        pid_b = _create_patient(doctor_client, data={
            "first_name": "Jane", "last_name": "Smith",
            "date_of_birth": "1985-06-15", "gender": "Female",
            "clinic_id": "22222222-2222-2222-2222-222222222222",
            "contact_number": "+918888888888",
        })
        vid_a = _create_visit(doctor_client, pid_a)
        vid_b = _create_visit(doctor_client, pid_b)
        _post_vitals(doctor_client, vid_a, {"heart_rate": 72})
        _post_vitals(doctor_client, vid_b, {"heart_rate": 90})

        resp = doctor_client.get(f"/api/v1/patients/{pid_a}/vitals/trend")
        data = resp.json()["data"]
        assert len(data) == 1
        assert data[0]["heart_rate"] == 72

    def test_404_unknown_patient(self, doctor_client):
        resp = doctor_client.get(f"/api/v1/patients/{uuid4()}/vitals/trend")
        assert resp.status_code == 404
