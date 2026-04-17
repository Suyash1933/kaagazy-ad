"""Tests for Prescription API endpoints.

Endpoints under test:
  POST   /api/v1/visits/{visit_id}/prescriptions
  PUT    /api/v1/visits/{visit_id}/prescriptions/{prescription_id}
  PATCH  /api/v1/visits/{visit_id}/prescriptions/{prescription_id}/observation
  GET    /api/v1/visits/{visit_id}/prescriptions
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


SAMPLE_MED = {"name": "Amoxicillin", "dosage": "500mg", "frequency": "TID"}


def _create_visit(dc, patient_id: str) -> str:
    resp = dc.post("/api/v1/visits", json={
        "patient_id": patient_id,
        "doctor_id": str(MOCK_USER_ID),
        "visit_date": "2026-02-14T10:30:00Z",
    })
    assert resp.status_code == 201, resp.json()
    return resp.json()["data"]["visit"]["visit_id"]


def _create_prescription(dc, visit_id: str, medications=None) -> dict:
    meds = medications or [SAMPLE_MED]
    resp = dc.post(f"/api/v1/visits/{visit_id}/prescriptions", json={"medications": meds})
    assert resp.status_code == 201, resp.json()
    return resp.json()["data"]


# ─── TestCreatePrescription ───────────────────────────────────────────────────


class TestCreatePrescription:
    def test_201_creates_prescription(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        resp = doctor_client.post(
            f"/api/v1/visits/{visit_id}/prescriptions",
            json={"medications": [SAMPLE_MED]},
        )
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert data["visit_id"] == visit_id
        assert data["status"] == "Draft"
        assert len(data["medications"]) == 1
        assert data["medications"][0]["name"] == "Amoxicillin"

    def test_creates_multiple_medications(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        meds = [
            {"name": "Amoxicillin", "dosage": "500mg", "frequency": "TID"},
            {"name": "Ibuprofen", "dosage": "400mg", "frequency": "BID"},
        ]
        resp = doctor_client.post(
            f"/api/v1/visits/{visit_id}/prescriptions",
            json={"medications": meds},
        )
        assert resp.status_code == 201
        assert len(resp.json()["data"]["medications"]) == 2

    def test_stores_optional_fields(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        resp = doctor_client.post(
            f"/api/v1/visits/{visit_id}/prescriptions",
            json={
                "notes": "Take with food",
                "valid_until": "2026-12-31",
                "medications": [{
                    "name": "Metformin",
                    "dosage": "500mg",
                    "frequency": "BD",
                    "route": "Oral",
                    "duration": "30 days",
                    "instructions": "With meals",
                    "quantity": 60,
                    "refills_allowed": 2,
                }],
            },
        )
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert data["notes"] == "Take with food"
        assert data["valid_until"] == "2026-12-31"
        med = data["medications"][0]
        assert med["route"] == "Oral"
        assert med["duration"] == "30 days"
        assert med["instructions"] == "With meals"
        assert med["quantity"] == 60
        assert med["refills_allowed"] == 2

    def test_prescribed_by_set_to_current_user(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        resp = doctor_client.post(
            f"/api/v1/visits/{visit_id}/prescriptions",
            json={"medications": [SAMPLE_MED]},
        )
        assert resp.status_code == 201
        assert resp.json()["data"]["prescribed_by"] == str(MOCK_USER_ID)

    def test_422_empty_medications(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        resp = doctor_client.post(
            f"/api/v1/visits/{visit_id}/prescriptions",
            json={"medications": []},
        )
        assert resp.status_code == 422

    def test_404_unknown_visit(self, doctor_client):
        resp = doctor_client.post(
            f"/api/v1/visits/{uuid4()}/prescriptions",
            json={"medications": [SAMPLE_MED]},
        )
        assert resp.status_code == 404

    def test_multiple_prescriptions_same_visit(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        _create_prescription(doctor_client, visit_id)
        _create_prescription(doctor_client, visit_id, [{"name": "Ibuprofen", "dosage": "400mg", "frequency": "BID"}])
        resp = doctor_client.get(f"/api/v1/visits/{visit_id}/prescriptions")
        assert len(resp.json()["data"]) == 2


# ─── TestGetPrescriptions ─────────────────────────────────────────────────────


class TestGetPrescriptions:
    def test_200_empty_list_when_no_prescriptions(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        resp = doctor_client.get(f"/api/v1/visits/{visit_id}/prescriptions")
        assert resp.status_code == 200
        assert resp.json()["data"] == []

    def test_returns_created_prescriptions(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        _create_prescription(doctor_client, visit_id)
        _create_prescription(doctor_client, visit_id, [{"name": "Ibuprofen", "dosage": "400mg", "frequency": "BID"}])
        resp = doctor_client.get(f"/api/v1/visits/{visit_id}/prescriptions")
        assert resp.status_code == 200
        assert len(resp.json()["data"]) == 2

    def test_prescriptions_not_mixed_between_visits(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit1 = _create_visit(doctor_client, patient_id)
        visit2 = _create_visit(doctor_client, patient_id)
        _create_prescription(doctor_client, visit1)
        resp = doctor_client.get(f"/api/v1/visits/{visit2}/prescriptions")
        assert resp.status_code == 200
        assert resp.json()["data"] == []

    def test_404_unknown_visit(self, doctor_client):
        resp = doctor_client.get(f"/api/v1/visits/{uuid4()}/prescriptions")
        assert resp.status_code == 404

    def test_response_includes_medication_details(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        _create_prescription(doctor_client, visit_id)
        resp = doctor_client.get(f"/api/v1/visits/{visit_id}/prescriptions")
        assert resp.status_code == 200
        med = resp.json()["data"][0]["medications"][0]
        assert med["name"] == "Amoxicillin"
        assert med["dosage"] == "500mg"
        assert med["frequency"] == "TID"


# ─── TestUpdatePrescription ───────────────────────────────────────────────────


class TestUpdatePrescription:
    def test_replaces_medication_list(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        prescription = _create_prescription(doctor_client, visit_id)
        prescription_id = prescription["prescription_id"]

        resp = doctor_client.put(
            f"/api/v1/visits/{visit_id}/prescriptions/{prescription_id}",
            json={"medications": [{"name": "Paracetamol", "dosage": "1g", "frequency": "QID"}]},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert len(data["medications"]) == 1
        assert data["medications"][0]["name"] == "Paracetamol"

    def test_empty_medications_discontinues(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        prescription = _create_prescription(doctor_client, visit_id)
        prescription_id = prescription["prescription_id"]

        resp = doctor_client.put(
            f"/api/v1/visits/{visit_id}/prescriptions/{prescription_id}",
            json={"medications": []},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["status"] == "Discontinued"

    def test_updates_notes_and_valid_until(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        prescription = _create_prescription(doctor_client, visit_id)
        prescription_id = prescription["prescription_id"]

        resp = doctor_client.put(
            f"/api/v1/visits/{visit_id}/prescriptions/{prescription_id}",
            json={"notes": "Updated notes", "valid_until": "2026-06-30", "medications": [SAMPLE_MED]},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["notes"] == "Updated notes"
        assert data["valid_until"] == "2026-06-30"

    def test_status_draft_when_medications_present(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        prescription = _create_prescription(doctor_client, visit_id)
        prescription_id = prescription["prescription_id"]

        resp = doctor_client.put(
            f"/api/v1/visits/{visit_id}/prescriptions/{prescription_id}",
            json={"medications": [SAMPLE_MED]},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["status"] == "Draft"

    def test_404_wrong_visit_for_prescription(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        prescription = _create_prescription(doctor_client, visit_id)
        prescription_id = prescription["prescription_id"]

        resp = doctor_client.put(
            f"/api/v1/visits/{uuid4()}/prescriptions/{prescription_id}",
            json={"medications": [SAMPLE_MED]},
        )
        assert resp.status_code == 404

    def test_404_unknown_prescription(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        resp = doctor_client.put(
            f"/api/v1/visits/{visit_id}/prescriptions/{uuid4()}",
            json={"medications": [SAMPLE_MED]},
        )
        assert resp.status_code == 404


# ─── TestPatchObservation ─────────────────────────────────────────────────────


class TestPatchObservation:
    def test_updates_observation_text(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        prescription = _create_prescription(doctor_client, visit_id)
        prescription_id = prescription["prescription_id"]

        resp = doctor_client.patch(
            f"/api/v1/visits/{visit_id}/prescriptions/{prescription_id}/observation",
            json={"observation": "Patient tolerated medication well"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["observation"] == "Patient tolerated medication well"

    def test_overwrites_previous_observation(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        prescription = _create_prescription(doctor_client, visit_id)
        prescription_id = prescription["prescription_id"]

        doctor_client.patch(
            f"/api/v1/visits/{visit_id}/prescriptions/{prescription_id}/observation",
            json={"observation": "First observation"},
        )
        resp = doctor_client.patch(
            f"/api/v1/visits/{visit_id}/prescriptions/{prescription_id}/observation",
            json={"observation": "Second observation"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["observation"] == "Second observation"

    def test_medications_unchanged_after_observation_patch(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        prescription = _create_prescription(doctor_client, visit_id)
        prescription_id = prescription["prescription_id"]

        resp = doctor_client.patch(
            f"/api/v1/visits/{visit_id}/prescriptions/{prescription_id}/observation",
            json={"observation": "Observation text"},
        )
        assert resp.status_code == 200
        assert len(resp.json()["data"]["medications"]) == 1
        assert resp.json()["data"]["medications"][0]["name"] == "Amoxicillin"

    def test_404_wrong_visit(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        prescription = _create_prescription(doctor_client, visit_id)
        prescription_id = prescription["prescription_id"]

        resp = doctor_client.patch(
            f"/api/v1/visits/{uuid4()}/prescriptions/{prescription_id}/observation",
            json={"observation": "Should not work"},
        )
        assert resp.status_code == 404

    def test_404_unknown_prescription(self, doctor_client):
        patient_id = _create_patient(doctor_client)
        visit_id = _create_visit(doctor_client, patient_id)
        resp = doctor_client.patch(
            f"/api/v1/visits/{visit_id}/prescriptions/{uuid4()}/observation",
            json={"observation": "Should not work"},
        )
        assert resp.status_code == 404
