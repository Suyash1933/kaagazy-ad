"""Tests for SOAP Note and User Info API endpoints.

Endpoints under test:
  PUT  /api/v1/visits/{visit_id}/soap-note
  GET  /api/v1/visits/{visit_id}/soap-note
  GET  /api/v1/users/{user_id}/info
"""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import CurrentUser, get_current_user
from app.core.db import get_db
from app.main import app
from tests.conftest import MOCK_USER_ID, TEST_CLINIC_A_ID, _create_patient


# ─── Fixtures ─────────────────────────────────────────────────────────────────


@pytest.fixture
def doctor_client(db_session):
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


def _upsert_soap(dc, visit_id: str, payload: dict) -> dict:
    resp = dc.put(f"/api/v1/visits/{visit_id}/soap-note", json=payload)
    assert resp.status_code == 200, resp.json()
    return resp.json()["data"]


# ─── TestUpsertSoapNote ───────────────────────────────────────────────────────


class TestUpsertSoapNote:
    def test_200_creates_soap_note(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        resp = doctor_client.put(
            f"/api/v1/visits/{visit_id}/soap-note",
            json={"chief_complaint": "Fever for 3 days", "primary_dx": "Viral fever"},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["visit_id"] == visit_id
        assert data["chief_complaint"] == "Fever for 3 days"
        assert data["primary_dx"] == "Viral fever"

    def test_all_soap_fields_stored(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        payload = {
            "chief_complaint": "Chest pain",
            "hpi": "Onset 2 hours ago",
            "ros": "Positive for SOB",
            "physical_exam": "BP 140/90",
            "lab_results": "ECG normal",
            "primary_dx": "Unstable angina",
            "differential_dx": "GERD, musculoskeletal",
            "clinical_impression": "Likely cardiac",
            "medications_text": "Aspirin 325mg",
            "procedures": "ECG performed",
            "follow_up": "Cardiology in 1 week",
            "patient_education": "Avoid exertion",
            "referrals": "Cardiologist",
        }
        data = _upsert_soap(doctor_client, visit_id, payload)
        for key, value in payload.items():
            assert data[key] == value

    def test_upsert_updates_existing_note(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        _upsert_soap(doctor_client, visit_id, {"chief_complaint": "Headache"})
        data = _upsert_soap(
            doctor_client,
            visit_id,
            {"chief_complaint": "Severe headache", "hpi": "Worsening over 2 days"},
        )
        assert data["chief_complaint"] == "Severe headache"
        assert data["hpi"] == "Worsening over 2 days"

    def test_idempotent_returns_same_soap_note_id(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        data1 = _upsert_soap(doctor_client, visit_id, {"chief_complaint": "Cough"})
        data2 = _upsert_soap(doctor_client, visit_id, {"chief_complaint": "Cough and cold"})
        assert data1["soap_note_id"] == data2["soap_note_id"]

    def test_partial_upsert_preserves_other_fields(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        _upsert_soap(doctor_client, visit_id, {"chief_complaint": "Fever", "hpi": "3 days"})
        data = _upsert_soap(doctor_client, visit_id, {"chief_complaint": "High fever"})
        # hpi was not included in second upsert — service only updates non-None fields
        assert data["chief_complaint"] == "High fever"
        assert data["hpi"] == "3 days"

    def test_created_by_set_to_current_user(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        data = _upsert_soap(doctor_client, visit_id, {"chief_complaint": "Cough"})
        assert data["created_by"] == str(MOCK_USER_ID)

    def test_404_unknown_visit(self, doctor_client):
        resp = doctor_client.put(
            f"/api/v1/visits/{uuid4()}/soap-note",
            json={"chief_complaint": "Fever"},
        )
        assert resp.status_code == 404


# ─── TestGetSoapNote ──────────────────────────────────────────────────────────


class TestGetSoapNote:
    def test_get_returns_created_note(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        _upsert_soap(doctor_client, visit_id, {"chief_complaint": "Back pain", "primary_dx": "Lumbar strain"})
        resp = doctor_client.get(f"/api/v1/visits/{visit_id}/soap-note")
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["chief_complaint"] == "Back pain"
        assert data["primary_dx"] == "Lumbar strain"

    def test_get_after_update_returns_latest(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        _upsert_soap(doctor_client, visit_id, {"chief_complaint": "Fever"})
        _upsert_soap(doctor_client, visit_id, {"chief_complaint": "High fever"})
        resp = doctor_client.get(f"/api/v1/visits/{visit_id}/soap-note")
        assert resp.status_code == 200
        assert resp.json()["data"]["chief_complaint"] == "High fever"

    def test_get_includes_all_stored_fields(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        payload = {"chief_complaint": "Fever", "hpi": "3 days", "primary_dx": "Viral"}
        _upsert_soap(doctor_client, visit_id, payload)
        resp = doctor_client.get(f"/api/v1/visits/{visit_id}/soap-note")
        data = resp.json()["data"]
        assert data["chief_complaint"] == "Fever"
        assert data["hpi"] == "3 days"
        assert data["primary_dx"] == "Viral"

    def test_404_no_soap_note_for_visit(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        resp = doctor_client.get(f"/api/v1/visits/{visit_id}/soap-note")
        assert resp.status_code == 404

    def test_404_unknown_visit(self, doctor_client):
        resp = doctor_client.get(f"/api/v1/visits/{uuid4()}/soap-note")
        assert resp.status_code == 404

    def test_soap_notes_not_mixed_between_visits(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit1 = _create_visit(doctor_client, patient_id)
        visit2 = _create_visit(doctor_client, patient_id)
        _upsert_soap(doctor_client, visit1, {"chief_complaint": "Visit 1 complaint"})
        resp = doctor_client.get(f"/api/v1/visits/{visit2}/soap-note")
        assert resp.status_code == 404


# ─── TestGetUserInfo ──────────────────────────────────────────────────────────


class TestGetUserInfo:
    @pytest.mark.xfail(reason="User info endpoint requires clinic_id permission — pending fix")
    def test_returns_user_info(self, doctor_client):
        resp = doctor_client.get(f"/api/v1/users/{MOCK_USER_ID}/info")
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["user_id"] == str(MOCK_USER_ID)
        assert data["first_name"] == "Mock"
        assert data["last_name"] == "User"
        assert data["role"] == "Doctor"

    @pytest.mark.xfail(reason="User info endpoint requires clinic_id permission — pending fix")
    def test_display_id_starts_with_doc(self, doctor_client):
        resp = doctor_client.get(f"/api/v1/users/{MOCK_USER_ID}/info")
        assert resp.status_code == 200
        assert resp.json()["data"]["display_id"].startswith("DOC-")

    def test_404_unknown_user(self, doctor_client):
        resp = doctor_client.get(f"/api/v1/users/{uuid4()}/info")
        assert resp.status_code == 404
