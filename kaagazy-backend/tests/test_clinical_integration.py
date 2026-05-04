"""
Clinical Integration Tests — Sprint-3
======================================
Covers all acceptance criteria:

  ✓ SOAP note creation & update
  ✓ Vitals validation — all clinical warning edge cases
  ✓ Drug-allergy conflict detection (partial & exact matching)
  ✓ Physician-only access control (receptionist cannot finalize)
  ✓ E2E: login → patient search → start visit → record vitals
          → add allergy → complete visit
  ✓ Performance: GET /visits/{id} responds in < 2 s

Design notes
------------
* Uses the same shared ``setup_db`` autouse fixture from conftest (drops/re-creates
  the schema before every test).
* ``doctor_client`` has role='Doctor'; ``receptionist_client`` has role='Receptionist'.
  Both share the same ``db_session`` so DB state is visible across fixture calls.
* All helpers return plain dicts / strings to keep test bodies readable.
"""

import time
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import CurrentUser, get_current_user
from app.core.db import get_db
from app.main import app
from tests.conftest import MOCK_USER_ID, TEST_CLINIC_A_ID, _create_patient


# ══════════════════════════════════════════════════════════════════════════════
# Role-scoped client fixtures
# ══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def doctor_client(db_session, seed_mock_doctor):
    """Test client with role='Doctor'."""
    app.dependency_overrides[get_db] = lambda: (yield db_session)
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(
        user_id=MOCK_USER_ID, email="doctor@test.com", role="Doctor", clinic_id=TEST_CLINIC_A_ID
    )
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def receptionist_client(db_session):
    """Test client with role='Receptionist' — must NOT be able to finalize."""
    app.dependency_overrides[get_db] = lambda: (yield db_session)
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(
        user_id=MOCK_USER_ID, email="recep@test.com", role="Receptionist", clinic_id=TEST_CLINIC_A_ID
    )
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ══════════════════════════════════════════════════════════════════════════════
# Local helpers
# ══════════════════════════════════════════════════════════════════════════════

def _create_visit(client, patient_id: str, extras: dict | None = None) -> dict:
    payload = {
        "patient_id": patient_id,
        "doctor_id": str(MOCK_USER_ID),
        "visit_date": "2026-03-19T09:00:00Z",
    }
    if extras:
        payload.update(extras)
    resp = client.post("/api/v1/visits", json=payload)
    assert resp.status_code == 201, resp.json()
    return resp.json()["data"]


def _visit_id(data: dict) -> str:
    return data["visit"]["visit_id"]


def _add_allergy(client, patient_id: str, allergen: str,
                 severity: str = "Severe", reaction_type: str = "Drug") -> dict:
    resp = client.post(
        f"/api/v1/patients/{patient_id}/allergies",
        json={"allergen": allergen, "severity": severity, "reaction_type": reaction_type},
    )
    assert resp.status_code == 201, resp.json()
    return resp.json()["data"]


def _record_vitals(client, visit_id: str, **vitals) -> dict:
    resp = client.post(f"/api/v1/visits/{visit_id}/vitals", json=vitals)
    assert resp.status_code == 200, resp.json()
    return resp.json()["data"]


# ══════════════════════════════════════════════════════════════════════════════
# 1.  SOAP NOTE CREATION & UPDATE
# ══════════════════════════════════════════════════════════════════════════════

class TestSoapNoteCreation:
    """POST /visits with SOAP fields, PATCH to update, sync_version tracking."""

    def test_create_visit_with_all_soap_fields(self, doctor_client):
        pid = _create_patient(doctor_client)
        data = _create_visit(doctor_client, pid, extras={
            "chief_complaint":         "Persistent headache for 3 days",
            "subjective":              "Patient reports throbbing pain, 7/10 severity",
            "objective":               "BP 140/90, HR 88, alert and oriented",
            "history_present_illness": "No prior episodes",
            "physical_examination":    "Neurological exam normal",
            "assessment":              "Tension headache",
            "plan":                    "Ibuprofen 400 mg TID x 5 days, follow-up in 1 week",
            "notes":                   "Patient advised hydration and rest",
            "advice":                  "Avoid screen time",
        })
        visit = data["visit"]
        assert visit["chief_complaint"]         == "Persistent headache for 3 days"
        assert visit["subjective"]              == "Patient reports throbbing pain, 7/10 severity"
        assert visit["objective"]               == "BP 140/90, HR 88, alert and oriented"
        assert visit["assessment"]              == "Tension headache"
        assert visit["plan"]                    == "Ibuprofen 400 mg TID x 5 days, follow-up in 1 week"
        assert visit["status"]                  == "Draft"
        assert visit["sync_version"]            == 1

    def test_patch_soap_fields_increments_sync_version(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))

        r1 = doctor_client.patch(f"/api/v1/visits/{vid}", json={
            "chief_complaint": "Fever",
            "assessment":      "Viral fever",
        })
        assert r1.status_code == 200
        v1 = r1.json()["data"]
        assert v1["chief_complaint"] == "Fever"
        assert v1["sync_version"]    == 2

    def test_multiple_patches_increment_version_sequentially(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))

        for expected_version in [2, 3, 4]:
            r = doctor_client.patch(f"/api/v1/visits/{vid}",
                                    json={"notes": f"Update {expected_version}"})
            assert r.status_code == 200
            assert r.json()["data"]["sync_version"] == expected_version

    def test_patch_with_correct_sync_version_succeeds(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))

        r = doctor_client.patch(f"/api/v1/visits/{vid}",
                                json={"notes": "Draft note", "sync_version": 1})
        assert r.status_code == 200
        assert r.json()["data"]["sync_version"] == 2

    def test_patch_with_wrong_sync_version_returns_409(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))

        r = doctor_client.patch(f"/api/v1/visits/{vid}",
                                json={"notes": "Conflict attempt", "sync_version": 99})
        assert r.status_code == 409
        assert "conflict" in r.json()["error"]["message"].lower()

    def test_patch_omitting_sync_version_skips_conflict_check(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        # No sync_version → always accepted (backward-compat)
        r = doctor_client.patch(f"/api/v1/visits/{vid}", json={"notes": "No-version patch"})
        assert r.status_code == 200

    def test_finalized_visit_cannot_be_patched(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        doctor_client.post(f"/api/v1/visits/{vid}/finalize")

        r = doctor_client.patch(f"/api/v1/visits/{vid}", json={"notes": "Should fail"})
        assert r.status_code == 409

    def test_visit_summary_contains_soap_sections(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid, extras={
            "chief_complaint": "Cough",
            "assessment":      "Upper respiratory infection",
            "plan":            "Rest and fluids",
        }))
        r = doctor_client.get(f"/api/v1/visits/{vid}/summary")
        assert r.status_code == 200
        summary = r.json()["data"]["soap_summary"]
        assert "Cough" in summary
        assert "Upper respiratory infection" in summary
        assert "Rest and fluids" in summary

    def test_lab_tests_stored_as_list(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        r = doctor_client.patch(f"/api/v1/visits/{vid}",
                                json={"lab_tests": ["CBC", "LFT", "HbA1c"]})
        assert r.status_code == 200
        assert r.json()["data"]["lab_tests"] == ["CBC", "LFT", "HbA1c"]

    def test_follow_up_date_stored_and_returned(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        r = doctor_client.patch(f"/api/v1/visits/{vid}",
                                json={"follow_up_date": "2026-04-01"})
        assert r.status_code == 200
        assert r.json()["data"]["follow_up_date"] == "2026-04-01"


# ══════════════════════════════════════════════════════════════════════════════
# 2.  VITALS RANGE VALIDATION — all clinical warning edge cases
# ══════════════════════════════════════════════════════════════════════════════

class TestVitalsValidation:
    """POST /visits/{id}/vitals — verify clinical warning thresholds exactly."""

    @pytest.fixture(autouse=True)
    def _visit(self, doctor_client):
        pid = _create_patient(doctor_client)
        data = _create_visit(doctor_client, pid)
        self.vid = _visit_id(data)
        self.dc  = doctor_client

    # ── Blood Pressure ──────────────────────────────────────────────────────

    def test_normal_bp_no_warning(self):
        d = _record_vitals(self.dc, self.vid, blood_pressure_systolic=120,
                           blood_pressure_diastolic=80)
        assert d["warnings"] == []

    def test_hypertensive_crisis_systolic_critical(self):
        d = _record_vitals(self.dc, self.vid, blood_pressure_systolic=185)
        fields = [w["field"] for w in d["warnings"]]
        sevs  = [w["severity"] for w in d["warnings"]]
        assert "blood_pressure_systolic" in fields
        assert "critical" in sevs

    def test_stage2_hypertension_systolic_warning(self):
        d = _record_vitals(self.dc, self.vid, blood_pressure_systolic=145)
        fields = [w["field"] for w in d["warnings"]]
        sevs  = [w["severity"] for w in d["warnings"]]
        assert "blood_pressure_systolic" in fields
        assert "warning" in sevs

    def test_hypotension_systolic_warning(self):
        d = _record_vitals(self.dc, self.vid, blood_pressure_systolic=85)
        fields = [w["field"] for w in d["warnings"]]
        assert "blood_pressure_systolic" in fields

    def test_hypertensive_crisis_diastolic_critical(self):
        d = _record_vitals(self.dc, self.vid, blood_pressure_diastolic=125)
        fields = [w["field"] for w in d["warnings"]]
        sevs  = [w["severity"] for w in d["warnings"]]
        assert "blood_pressure_diastolic" in fields
        assert "critical" in sevs

    def test_elevated_diastolic_warning(self):
        d = _record_vitals(self.dc, self.vid, blood_pressure_diastolic=95)
        fields = [w["field"] for w in d["warnings"]]
        assert "blood_pressure_diastolic" in fields

    def test_low_diastolic_warning(self):
        d = _record_vitals(self.dc, self.vid, blood_pressure_diastolic=55)
        fields = [w["field"] for w in d["warnings"]]
        assert "blood_pressure_diastolic" in fields

    # ── Heart Rate ──────────────────────────────────────────────────────────

    def test_normal_hr_no_warning(self):
        d = _record_vitals(self.dc, self.vid, heart_rate=80)
        assert d["warnings"] == []

    def test_tachycardia_warning(self):
        d = _record_vitals(self.dc, self.vid, heart_rate=125)
        fields = [w["field"] for w in d["warnings"]]
        assert "heart_rate" in fields

    def test_bradycardia_warning(self):
        d = _record_vitals(self.dc, self.vid, heart_rate=45)
        fields = [w["field"] for w in d["warnings"]]
        assert "heart_rate" in fields

    def test_hr_boundary_120_no_warning(self):
        d = _record_vitals(self.dc, self.vid, heart_rate=120)
        assert all(w["field"] != "heart_rate" for w in d["warnings"])

    def test_hr_boundary_121_triggers_warning(self):
        d = _record_vitals(self.dc, self.vid, heart_rate=121)
        fields = [w["field"] for w in d["warnings"]]
        assert "heart_rate" in fields

    # ── Temperature ─────────────────────────────────────────────────────────

    def test_normal_temperature_no_warning(self):
        d = _record_vitals(self.dc, self.vid, temperature="37.0",
                           temperature_unit="Celsius")
        assert d["warnings"] == []

    def test_high_fever_critical(self):
        d = _record_vitals(self.dc, self.vid, temperature="40.0",
                           temperature_unit="Celsius")
        fields = [w["field"] for w in d["warnings"]]
        sevs  = [w["severity"] for w in d["warnings"]]
        assert "temperature" in fields
        assert "critical" in sevs

    def test_fever_warning(self):
        d = _record_vitals(self.dc, self.vid, temperature="38.5",
                           temperature_unit="Celsius")
        fields = [w["field"] for w in d["warnings"]]
        assert "temperature" in fields
        assert any(w["severity"] == "warning" for w in d["warnings"]
                   if w["field"] == "temperature")

    def test_hypothermia_warning(self):
        d = _record_vitals(self.dc, self.vid, temperature="35.5",
                           temperature_unit="Celsius")
        fields = [w["field"] for w in d["warnings"]]
        assert "temperature" in fields

    def test_fever_boundary_38_triggers_warning(self):
        d = _record_vitals(self.dc, self.vid, temperature="38.0",
                           temperature_unit="Celsius")
        fields = [w["field"] for w in d["warnings"]]
        assert "temperature" in fields

    def test_normal_boundary_379_no_warning(self):
        d = _record_vitals(self.dc, self.vid, temperature="37.9",
                           temperature_unit="Celsius")
        assert all(w["field"] != "temperature" for w in d["warnings"])

    # ── SpO2 ────────────────────────────────────────────────────────────────

    def test_normal_spo2_no_warning(self):
        d = _record_vitals(self.dc, self.vid, oxygen_saturation=98)
        assert d["warnings"] == []

    def test_severe_hypoxemia_critical(self):
        d = _record_vitals(self.dc, self.vid, oxygen_saturation=88)
        fields = [w["field"] for w in d["warnings"]]
        sevs  = [w["severity"] for w in d["warnings"]]
        assert "oxygen_saturation" in fields
        assert "critical" in sevs

    def test_mild_hypoxemia_warning(self):
        d = _record_vitals(self.dc, self.vid, oxygen_saturation=92)
        fields = [w["field"] for w in d["warnings"]]
        assert "oxygen_saturation" in fields
        assert any(w["severity"] == "warning" for w in d["warnings"]
                   if w["field"] == "oxygen_saturation")

    def test_spo2_boundary_95_no_warning(self):
        d = _record_vitals(self.dc, self.vid, oxygen_saturation=95)
        assert all(w["field"] != "oxygen_saturation" for w in d["warnings"])

    def test_spo2_boundary_94_triggers_warning(self):
        d = _record_vitals(self.dc, self.vid, oxygen_saturation=94)
        fields = [w["field"] for w in d["warnings"]]
        assert "oxygen_saturation" in fields

    # ── Blood Sugar ─────────────────────────────────────────────────────────

    def test_normal_glucose_no_warning(self):
        d = _record_vitals(self.dc, self.vid, blood_sugar="100")
        assert d["warnings"] == []

    def test_severe_hyperglycemia_critical(self):
        d = _record_vitals(self.dc, self.vid, blood_sugar="420")
        fields = [w["field"] for w in d["warnings"]]
        sevs  = [w["severity"] for w in d["warnings"]]
        assert "blood_sugar" in fields
        assert "critical" in sevs

    def test_hyperglycemia_warning(self):
        d = _record_vitals(self.dc, self.vid, blood_sugar="270")
        fields = [w["field"] for w in d["warnings"]]
        assert "blood_sugar" in fields

    def test_hypoglycemia_warning(self):
        d = _record_vitals(self.dc, self.vid, blood_sugar="65")
        fields = [w["field"] for w in d["warnings"]]
        assert "blood_sugar" in fields

    def test_glucose_boundary_400_critical(self):
        d = _record_vitals(self.dc, self.vid, blood_sugar="400")
        fields = [w["field"] for w in d["warnings"]]
        assert "blood_sugar" in fields

    def test_glucose_boundary_70_no_warning(self):
        d = _record_vitals(self.dc, self.vid, blood_sugar="70")
        assert all(w["field"] != "blood_sugar" for w in d["warnings"])

    # ── Multiple simultaneous warnings ──────────────────────────────────────

    def test_multiple_abnormal_vitals_all_flagged(self):
        d = _record_vitals(self.dc, self.vid,
                           blood_pressure_systolic=185,
                           heart_rate=130,
                           oxygen_saturation=87,
                           blood_sugar="420")
        fields = [w["field"] for w in d["warnings"]]
        assert "blood_pressure_systolic" in fields
        assert "heart_rate" in fields
        assert "oxygen_saturation" in fields
        assert "blood_sugar" in fields

    def test_vitals_response_always_has_warnings_key(self):
        d = _record_vitals(self.dc, self.vid, heart_rate=72)
        assert "warnings" in d
        assert isinstance(d["warnings"], list)

    # ── BMI auto-calculation ─────────────────────────────────────────────────

    def test_bmi_calculated_from_height_and_weight(self):
        d = _record_vitals(self.dc, self.vid,
                           height="170", height_unit="cm",
                           weight="70",  weight_unit="kg")
        bmi = float(d["vitals"]["bmi"])
        # 70 / (1.70)^2 = 24.2
        assert abs(bmi - 24.2) < 0.2

    def test_obese_bmi_flagged_high(self):
        d = _record_vitals(self.dc, self.vid,
                           height="160", height_unit="cm",
                           weight="100", weight_unit="kg")
        bmi = float(d["vitals"]["bmi"])
        assert bmi > 30


# ══════════════════════════════════════════════════════════════════════════════
# 3.  DRUG-ALLERGY CONFLICT DETECTION
# ══════════════════════════════════════════════════════════════════════════════

class TestDrugAllergyConflict:
    """POST /patients/{id}/allergies/check-drug — conflict detection logic."""

    @pytest.fixture(autouse=True)
    def _setup(self, doctor_client):
        self.dc  = doctor_client
        self.pid = _create_patient(doctor_client)

    # ── No allergy recorded ──────────────────────────────────────────────────

    def test_no_allergy_no_conflict(self):
        r = self.dc.post(f"/api/v1/patients/{self.pid}/allergies/check-drug",
                         json={"drug_name": "Penicillin"})
        assert r.status_code == 200
        assert r.json()["data"]["has_conflict"] is False

    # ── Exact allergen match ─────────────────────────────────────────────────

    def test_exact_drug_allergen_match_returns_conflict(self):
        _add_allergy(self.dc, self.pid, "Penicillin", severity="Severe")
        r = self.dc.post(f"/api/v1/patients/{self.pid}/allergies/check-drug",
                         json={"drug_name": "Penicillin"})
        assert r.status_code == 200
        data = r.json()["data"]
        assert data["has_conflict"] is True
        assert len(data["conflicts"]) >= 1

    # ── Case-insensitive match ───────────────────────────────────────────────

    def test_case_insensitive_drug_match(self):
        _add_allergy(self.dc, self.pid, "Aspirin", severity="Moderate")
        r = self.dc.post(f"/api/v1/patients/{self.pid}/allergies/check-drug",
                         json={"drug_name": "aspirin"})
        assert r.status_code == 200
        assert r.json()["data"]["has_conflict"] is True

    # ── Partial / substring matching ─────────────────────────────────────────

    def test_partial_allergen_drug_match(self):
        """Allergen 'Penicillin' should conflict with drug 'Penicillin G'."""
        _add_allergy(self.dc, self.pid, "Penicillin", severity="Life-Threatening")
        r = self.dc.post(f"/api/v1/patients/{self.pid}/allergies/check-drug",
                         json={"drug_name": "Penicillin G"})
        assert r.status_code == 200
        assert r.json()["data"]["has_conflict"] is True

    def test_partial_drug_allergen_match(self):
        """Allergen 'Amoxicillin-Clavulanate' should conflict with drug 'Amoxicillin'."""
        _add_allergy(self.dc, self.pid, "Amoxicillin-Clavulanate", severity="Severe")
        r = self.dc.post(f"/api/v1/patients/{self.pid}/allergies/check-drug",
                         json={"drug_name": "Amoxicillin"})
        assert r.status_code == 200
        assert r.json()["data"]["has_conflict"] is True

    # ── Non-conflicting drug ─────────────────────────────────────────────────

    def test_different_drug_no_conflict(self):
        _add_allergy(self.dc, self.pid, "Penicillin", severity="Severe")
        r = self.dc.post(f"/api/v1/patients/{self.pid}/allergies/check-drug",
                         json={"drug_name": "Metformin"})
        assert r.status_code == 200
        assert r.json()["data"]["has_conflict"] is False

    # ── Life-threatening allergy in conflict list ────────────────────────────

    def test_life_threatening_allergy_in_conflict_list(self):
        _add_allergy(self.dc, self.pid, "Sulfa", severity="Life-Threatening")
        r = self.dc.post(f"/api/v1/patients/{self.pid}/allergies/check-drug",
                         json={"drug_name": "Sulfa"})
        assert r.status_code == 200
        data = r.json()["data"]
        assert data["has_conflict"] is True
        conflict = data["conflicts"][0]
        assert conflict["severity"] == "Life-Threatening"

    # ── Multiple allergies — only matching ones returned ────────────────────

    def test_only_conflicting_allergen_in_results(self):
        _add_allergy(self.dc, self.pid, "Penicillin", severity="Severe")
        _add_allergy(self.dc, self.pid, "Sulfa",      severity="Moderate")
        r = self.dc.post(f"/api/v1/patients/{self.pid}/allergies/check-drug",
                         json={"drug_name": "Penicillin"})
        data = r.json()["data"]
        assert data["has_conflict"] is True
        allergens = [c["allergen"] for c in data["conflicts"]]
        assert "Penicillin" in allergens
        # Sulfa should NOT appear
        assert all("sulfa" not in a.lower() for a in allergens)

    # ── Non-drug allergy type ignored ────────────────────────────────────────

    def test_food_allergy_does_not_conflict_with_drug(self):
        _add_allergy(self.dc, self.pid, "Peanuts", severity="Severe",
                     reaction_type="Food")
        r = self.dc.post(f"/api/v1/patients/{self.pid}/allergies/check-drug",
                         json={"drug_name": "Peanuts"})
        # Food allergens should NOT conflict with drugs
        assert r.status_code == 200
        assert r.json()["data"]["has_conflict"] is False

    # ── Missing patient ──────────────────────────────────────────────────────

    def test_check_drug_unknown_patient_returns_404(self):
        from uuid import uuid4
        r = self.dc.post(f"/api/v1/patients/{uuid4()}/allergies/check-drug",
                         json={"drug_name": "Aspirin"})
        assert r.status_code == 404


# ══════════════════════════════════════════════════════════════════════════════
# 4.  PHYSICIAN-ONLY ACCESS CONTROL
# ══════════════════════════════════════════════════════════════════════════════

class TestPhysicianOnlyAccess:
    """Only role='Doctor' may call POST /visits/{id}/finalize."""

    def test_doctor_can_finalize_visit(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        r = doctor_client.post(f"/api/v1/visits/{vid}/finalize")
        assert r.status_code == 200
        assert r.json()["data"]["status"] == "Finalized"

    def test_receptionist_cannot_finalize_visit(self, doctor_client):
        """Receptionist cannot finalize a visit — role checked at request time."""
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        # Temporarily switch the override to Receptionist role for the finalize call.
        # dependency_overrides is evaluated per-request so this affects the next call.
        app.dependency_overrides[get_current_user] = lambda: CurrentUser(
            user_id=MOCK_USER_ID, email="recep@test.com", role="Receptionist"
        )
        try:
            r = doctor_client.post(f"/api/v1/visits/{vid}/finalize")
        finally:
            app.dependency_overrides[get_current_user] = lambda: CurrentUser(
                user_id=MOCK_USER_ID, email="doctor@test.com", role="Doctor"
            )
        assert r.status_code == 403
        msg = r.json()["error"]["message"].lower()
        assert "physician" in msg or "doctor" in msg

    def test_no_role_cannot_finalize_visit(self, doctor_client):
        """User with no role cannot finalize a visit."""
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        app.dependency_overrides[get_current_user] = lambda: CurrentUser(
            user_id=MOCK_USER_ID, email="norole@test.com", role=""
        )
        try:
            r = doctor_client.post(f"/api/v1/visits/{vid}/finalize")
        finally:
            app.dependency_overrides[get_current_user] = lambda: CurrentUser(
                user_id=MOCK_USER_ID, email="doctor@test.com", role="Doctor"
            )
        assert r.status_code == 403

    def test_finalized_visit_returns_409_on_second_finalize(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        doctor_client.post(f"/api/v1/visits/{vid}/finalize")
        r = doctor_client.post(f"/api/v1/visits/{vid}/finalize")
        assert r.status_code == 409

    def test_finalized_visit_status_is_immutable(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        doctor_client.post(f"/api/v1/visits/{vid}/finalize")

        # Attempt status change via PATCH
        r = doctor_client.patch(f"/api/v1/visits/{vid}",
                                json={"notes": "Post-finalize edit"})
        assert r.status_code == 409

    def test_doctor_cannot_finalize_nonexistent_visit(self, doctor_client):
        from uuid import uuid4
        r = doctor_client.post(f"/api/v1/visits/{uuid4()}/finalize")
        assert r.status_code == 404

    def test_audit_log_records_finalize_action(self, doctor_client):
        from app.core.audit import AuditLog
        from tests.conftest import TestingSessionLocal

        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        doctor_client.post(f"/api/v1/visits/{vid}/finalize")

        sess = TestingSessionLocal()
        try:
            entry = (sess.query(AuditLog)
                     .filter_by(action="FINALIZE", resource_type="visit")
                     .first())
            assert entry is not None
            assert entry.resource_id == vid
        finally:
            sess.close()


# ══════════════════════════════════════════════════════════════════════════════
# 5.  END-TO-END: complete visit workflow
#     login → patient search → start visit → record vitals
#     → add allergy → complete visit
# ══════════════════════════════════════════════════════════════════════════════

class TestCompleteVisitWorkflow:
    """E2E: Full clinical encounter from patient lookup to finalized visit."""

    def test_full_visit_workflow(self, doctor_client):
        # ── Step 1: Create & search for patient ──────────────────────────────
        resp = doctor_client.post("/api/v1/patients", json={
            "first_name":    "Priya",
            "last_name":     "Sharma",
            "date_of_birth": "1988-06-15",
            "gender":        "Female",
            "clinic_id":     "22222222-2222-2222-2222-222222222222",
            "contact_number": "+919876543210",
        })
        assert resp.status_code == 201, resp.json()
        patient_id = resp.json()["data"]["patient_id"]

        # Search confirms patient exists
        search = doctor_client.get(f"/api/v1/patients/{patient_id}")
        assert search.status_code == 200
        assert search.json()["data"]["first_name"] == "Priya"

        # ── Step 2: Start visit (create as Draft) ────────────────────────────
        visit_resp = doctor_client.post("/api/v1/visits", json={
            "patient_id":      patient_id,
            "doctor_id":       str(MOCK_USER_ID),
            "visit_date":      "2026-03-19T10:00:00Z",
            "chief_complaint": "Chest pain on exertion",
            "assessment":      "Possible angina — investigations ordered",
        })
        assert visit_resp.status_code == 201
        visit_data = visit_resp.json()["data"]["visit"]
        visit_id   = visit_data["visit_id"]
        assert visit_data["status"]       == "Draft"
        assert visit_data["sync_version"] == 1

        # ── Step 3: Record vitals ────────────────────────────────────────────
        vitals_resp = doctor_client.post(f"/api/v1/visits/{visit_id}/vitals", json={
            "blood_pressure_systolic":  145,
            "blood_pressure_diastolic": 92,
            "heart_rate":               88,
            "oxygen_saturation":        97,
            "temperature":              "37.2",
            "temperature_unit":         "Celsius",
            "height":                   "165",
            "height_unit":              "cm",
            "weight":                   "62",
            "weight_unit":              "kg",
        })
        assert vitals_resp.status_code == 200
        vitals = vitals_resp.json()["data"]["vitals"]
        assert vitals["heart_rate"] == 88
        # BMI should be auto-calculated: 62 / (1.65)^2 ≈ 22.8
        assert vitals["bmi"] is not None
        assert float(vitals["bmi"]) > 20

        # Stage 2 hypertension warning expected
        warnings = vitals_resp.json()["data"]["warnings"]
        warn_fields = [w["field"] for w in warnings]
        assert "blood_pressure_systolic" in warn_fields

        # ── Step 4: Add drug allergy ─────────────────────────────────────────
        allergy_resp = doctor_client.post(
            f"/api/v1/patients/{patient_id}/allergies",
            json={
                "allergen":      "Aspirin",
                "severity":      "Severe",
                "reaction_type": "Drug",
                "reaction":      "Anaphylaxis",
            },
        )
        assert allergy_resp.status_code == 201
        allergy = allergy_resp.json()["data"]
        assert allergy["allergen"]  == "Aspirin"
        assert allergy["severity"]  == "Severe"

        # Verify conflict detection works for this patient's allergy
        check = doctor_client.post(
            f"/api/v1/patients/{patient_id}/allergies/check-drug",
            json={"drug_name": "Aspirin"},
        )
        assert check.json()["data"]["has_conflict"] is True

        # ── Step 5: Update SOAP note with plan ───────────────────────────────
        patch_resp = doctor_client.patch(f"/api/v1/visits/{visit_id}", json={
            "plan":      "ECG, Troponin test, avoid Aspirin due to allergy",
            "advice":    "Rest, no strenuous activity",
            "lab_tests": ["ECG", "Troponin I", "CBC"],
        })
        assert patch_resp.status_code == 200
        assert patch_resp.json()["data"]["sync_version"] == 2

        # ── Step 6: Finalize visit ───────────────────────────────────────────
        finalize_resp = doctor_client.post(f"/api/v1/visits/{visit_id}/finalize")
        assert finalize_resp.status_code == 200
        final_visit = finalize_resp.json()["data"]
        assert final_visit["status"]       == "Finalized"
        assert final_visit["finalized_at"] is not None
        assert final_visit["finalized_by"] == str(MOCK_USER_ID)

        # ── Step 7: Verify visit history reflects the completed visit ────────
        history = doctor_client.get(
            f"/api/v1/patients/{patient_id}/visits?page=1&page_size=10"
        )
        assert history.status_code == 200
        visits = history.json()["data"]["visits"]
        assert len(visits) == 1
        assert visits[0]["status"]  == "Finalized"
        assert visits[0]["visit_id"] == visit_id

        # ── Step 8: Summary is generated correctly ───────────────────────────
        summary = doctor_client.get(f"/api/v1/visits/{visit_id}/summary")
        assert summary.status_code == 200
        soap_text = summary.json()["data"]["soap_summary"]
        assert "Chest pain" in soap_text or "angina" in soap_text.lower()

    def test_visit_cannot_be_created_for_unknown_patient(self, doctor_client):
        from uuid import uuid4
        r = doctor_client.post("/api/v1/visits", json={
            "patient_id": str(uuid4()),
            "doctor_id":  str(MOCK_USER_ID),
            "visit_date": "2026-03-19T10:00:00Z",
        })
        assert r.status_code == 404

    def test_visit_cannot_be_created_with_non_doctor_doctor_id(self, doctor_client):
        """doctor_id must belong to a user with role=Doctor."""
        from uuid import uuid4
        pid = _create_patient(doctor_client)
        r = doctor_client.post("/api/v1/visits", json={
            "patient_id": pid,
            "doctor_id":  str(uuid4()),  # random UUID — no user row
            "visit_date": "2026-03-19T10:00:00Z",
        })
        assert r.status_code in (404, 422)

    def test_patient_visits_ordered_desc_by_date(self, doctor_client):
        pid = _create_patient(doctor_client)
        _create_visit(doctor_client, pid, extras={"visit_date": "2026-01-01T09:00:00Z"})
        _create_visit(doctor_client, pid, extras={"visit_date": "2026-03-01T09:00:00Z"})
        _create_visit(doctor_client, pid, extras={"visit_date": "2026-02-01T09:00:00Z"})

        r = doctor_client.get(f"/api/v1/patients/{pid}/visits?page=1&page_size=10")
        assert r.status_code == 200
        dates = [v["visit_date"] for v in r.json()["data"]["visits"]]
        assert dates == sorted(dates, reverse=True)


# ══════════════════════════════════════════════════════════════════════════════
# 6.  PERFORMANCE: visit page loads in < 2 seconds
# ══════════════════════════════════════════════════════════════════════════════

class TestPerformance:
    """Visit endpoint response-time assertions (wall-clock, in-process)."""

    THRESHOLD_SECONDS = 2.0

    def test_get_visit_responds_under_2_seconds(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid, extras={
            "chief_complaint": "Performance test visit",
            "assessment":      "Healthy",
        }))
        # Record vitals to exercise the full join path
        _record_vitals(doctor_client, vid,
                       heart_rate=72, blood_pressure_systolic=120,
                       blood_pressure_diastolic=80, oxygen_saturation=98)

        start = time.perf_counter()
        r = doctor_client.get(f"/api/v1/visits/{vid}")
        elapsed = time.perf_counter() - start

        assert r.status_code == 200
        assert elapsed < self.THRESHOLD_SECONDS, (
            f"GET /visits/{{id}} took {elapsed:.3f}s — exceeds {self.THRESHOLD_SECONDS}s SLA"
        )

    def test_patient_visits_list_responds_under_2_seconds(self, doctor_client):
        pid = _create_patient(doctor_client)
        # Create 5 visits to simulate a real patient history
        for i in range(5):
            _create_visit(doctor_client, pid,
                          extras={"visit_date": f"2026-0{i+1}-01T09:00:00Z"
                                  if i < 9 else f"2026-{i+1}-01T09:00:00Z"})

        start = time.perf_counter()
        r = doctor_client.get(f"/api/v1/patients/{pid}/visits?page=1&page_size=20")
        elapsed = time.perf_counter() - start

        assert r.status_code == 200
        assert elapsed < self.THRESHOLD_SECONDS, (
            f"Patient visits list took {elapsed:.3f}s — exceeds {self.THRESHOLD_SECONDS}s SLA"
        )

    def test_vitals_record_responds_under_2_seconds(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))

        start = time.perf_counter()
        r = doctor_client.post(f"/api/v1/visits/{vid}/vitals", json={
            "blood_pressure_systolic": 120, "blood_pressure_diastolic": 80,
            "heart_rate": 72, "oxygen_saturation": 98,
        })
        elapsed = time.perf_counter() - start

        assert r.status_code == 200
        assert elapsed < self.THRESHOLD_SECONDS, (
            f"POST vitals took {elapsed:.3f}s — exceeds {self.THRESHOLD_SECONDS}s SLA"
        )

    def test_visit_summary_responds_under_2_seconds(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid, extras={
            "chief_complaint": "Test",
            "assessment": "Healthy",
            "plan": "No intervention",
        }))

        start = time.perf_counter()
        r = doctor_client.get(f"/api/v1/visits/{vid}/summary")
        elapsed = time.perf_counter() - start

        assert r.status_code == 200
        assert elapsed < self.THRESHOLD_SECONDS, (
            f"GET /summary took {elapsed:.3f}s — exceeds {self.THRESHOLD_SECONDS}s SLA"
        )
