"""Unit tests for Drug Master API (GET/POST/PUT/DELETE /api/v1/drugs)."""

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import CurrentUser, get_current_user
from app.core.constants import MOCK_EMAIL, MOCK_USER_ID, TEST_CLINIC_A_ID, TEST_CLINIC_B_ID
from app.main import app
from app.modules.prescription.models import DrugMaster

# ── Fixtures ──────────────────────────────────────────────────────────────────

ADMIN_USER_ID = MOCK_USER_ID  # re-use same UUID; role is what differs

def _admin_override():
    return CurrentUser(user_id=ADMIN_USER_ID, email=MOCK_EMAIL, role="Admin", clinic_id=None)

def _doctor_override():
    return CurrentUser(user_id=MOCK_USER_ID, email=MOCK_EMAIL, role="Doctor", clinic_id=TEST_CLINIC_A_ID)


@pytest.fixture
def admin_client(client):
    """TestClient where the current user is Admin (no clinic_id)."""
    app.dependency_overrides[get_current_user] = _admin_override
    yield client
    app.dependency_overrides[get_current_user] = _doctor_override  # restore doctor


@pytest.fixture
def global_drug(db_session):
    """Seed one global (clinic_id=None) drug directly in the DB."""
    drug = DrugMaster(
        drug_name="Paracetamol",
        generic_name="Paracetamol",
        drug_type="tablet",
        strength="500mg",
        unit="mg",
        is_controlled_substance=False,
        clinic_id=None,
    )
    db_session.add(drug)
    db_session.flush()
    return drug


@pytest.fixture
def clinic_drug(db_session):
    """Seed one clinic-specific drug for TEST_CLINIC_A."""
    drug = DrugMaster(
        drug_name="Amoxicillin (Brand A)",
        generic_name="Amoxicillin",
        drug_type="capsule",
        strength="250mg",
        unit="mg",
        is_controlled_substance=False,
        clinic_id=TEST_CLINIC_A_ID,
    )
    db_session.add(drug)
    db_session.flush()
    return drug


# ── Helpers ───────────────────────────────────────────────────────────────────

def _create_payload(**overrides):
    base = {
        "drug_name":    "Metformin",
        "generic_name": "Metformin",
        "drug_type":    "tablet",
        "strength":     "500mg",
        "unit":         "mg",
        "is_controlled_substance": False,
        "clinic_id":    None,
    }
    base.update(overrides)
    return base


# ── Search ────────────────────────────────────────────────────────────────────

class TestSearchDrugs:
    def test_returns_global_drug_by_prefix(self, client, global_drug):
        resp = client.get("/api/v1/drugs?q=Para")
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert any(d["generic_name"] == "Paracetamol" for d in data)

    def test_returns_clinic_drug_scoped_to_own_clinic(self, client, clinic_drug):
        resp = client.get("/api/v1/drugs?q=Amo")
        assert resp.status_code == 200
        ids = [d["drug_id"] for d in resp.json()["data"]]
        assert str(clinic_drug.drug_id) in ids

    def test_query_too_short_returns_422(self, client):
        resp = client.get("/api/v1/drugs?q=ab")
        assert resp.status_code == 422

    def test_empty_query_returns_422(self, client):
        resp = client.get("/api/v1/drugs?q=")
        assert resp.status_code == 422

    def test_no_results_returns_empty_list(self, client, global_drug):
        resp = client.get("/api/v1/drugs?q=zzz")
        assert resp.status_code == 200
        assert resp.json()["data"] == []

    def test_clinic_b_drug_not_visible_to_clinic_a(self, client, db_session):
        drug_b = DrugMaster(
            drug_name="DrugB",
            generic_name="DrugBgeneric",
            drug_type="tablet",
            strength="10mg",
            unit="mg",
            clinic_id=TEST_CLINIC_B_ID,
        )
        db_session.add(drug_b)
        db_session.flush()
        resp = client.get("/api/v1/drugs?q=DrugBgeneric")
        assert resp.status_code == 200
        assert resp.json()["data"] == []


# ── Create ────────────────────────────────────────────────────────────────────

class TestCreateDrug:
    def test_admin_creates_global_drug(self, admin_client):
        resp = admin_client.post("/api/v1/drugs", json=_create_payload())
        assert resp.status_code == 201
        body = resp.json()["data"]
        assert body["generic_name"] == "Metformin"
        assert body["clinic_id"] is None

    def test_doctor_cannot_create_global_drug(self, client):
        resp = client.post("/api/v1/drugs", json=_create_payload(clinic_id=None))
        assert resp.status_code == 403

    def test_doctor_creates_clinic_drug_for_own_clinic(self, client):
        payload = _create_payload(
            generic_name="Ibuprofen", drug_name="Ibuprofen",
            strength="400mg", clinic_id=str(TEST_CLINIC_A_ID),
        )
        resp = client.post("/api/v1/drugs", json=payload)
        assert resp.status_code == 201
        assert resp.json()["data"]["clinic_id"] == str(TEST_CLINIC_A_ID)

    def test_doctor_cannot_create_drug_for_other_clinic(self, client):
        payload = _create_payload(
            generic_name="Ibuprofen", drug_name="Ibuprofen",
            strength="400mg", clinic_id=str(TEST_CLINIC_B_ID),
        )
        resp = client.post("/api/v1/drugs", json=payload)
        assert resp.status_code == 403

    def test_duplicate_global_drug_returns_409(self, admin_client):
        admin_client.post("/api/v1/drugs", json=_create_payload())
        resp = admin_client.post("/api/v1/drugs", json=_create_payload())
        assert resp.status_code == 409

    def test_missing_required_fields_returns_422(self, admin_client):
        resp = admin_client.post("/api/v1/drugs", json={"drug_name": "X"})
        assert resp.status_code == 422


# ── Get single ────────────────────────────────────────────────────────────────

class TestGetDrug:
    def test_get_existing_drug(self, client, global_drug):
        resp = client.get(f"/api/v1/drugs/{global_drug.drug_id}")
        assert resp.status_code == 200
        assert resp.json()["data"]["drug_id"] == str(global_drug.drug_id)

    def test_get_nonexistent_drug_returns_404(self, client):
        from uuid import uuid4
        resp = client.get(f"/api/v1/drugs/{uuid4()}")
        assert resp.status_code == 404


# ── Update ────────────────────────────────────────────────────────────────────

class TestUpdateDrug:
    def test_admin_updates_global_drug(self, admin_client, global_drug):
        resp = admin_client.put(
            f"/api/v1/drugs/{global_drug.drug_id}",
            json={"manufacturer": "AstraZeneca"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["manufacturer"] == "AstraZeneca"

    def test_doctor_cannot_update_global_drug(self, client, global_drug):
        resp = client.put(
            f"/api/v1/drugs/{global_drug.drug_id}",
            json={"manufacturer": "Hacked"},
        )
        assert resp.status_code == 403

    def test_doctor_updates_own_clinic_drug(self, client, clinic_drug):
        resp = client.put(
            f"/api/v1/drugs/{clinic_drug.drug_id}",
            json={"manufacturer": "LocalPharma"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["manufacturer"] == "LocalPharma"

    def test_doctor_cannot_update_other_clinic_drug(self, client, db_session):
        drug_b = DrugMaster(
            drug_name="ClinicBDrug",
            generic_name="ClinicBGeneric",
            drug_type="tablet",
            strength="10mg",
            unit="mg",
            clinic_id=TEST_CLINIC_B_ID,
        )
        db_session.add(drug_b)
        db_session.flush()
        resp = client.put(f"/api/v1/drugs/{drug_b.drug_id}", json={"manufacturer": "X"})
        assert resp.status_code == 403

    def test_update_nonexistent_drug_returns_404(self, admin_client):
        from uuid import uuid4
        resp = admin_client.put(f"/api/v1/drugs/{uuid4()}", json={"manufacturer": "X"})
        assert resp.status_code == 404

    def test_duplicate_check_on_strength_change(self, admin_client, global_drug):
        # Create a second drug with different strength
        admin_client.post("/api/v1/drugs", json=_create_payload(
            generic_name="Paracetamol", drug_name="Paracetamol", strength="1000mg",
        ))
        # Try to update the first drug's strength to match the second → 409
        resp = admin_client.put(
            f"/api/v1/drugs/{global_drug.drug_id}",
            json={"strength": "1000mg"},
        )
        assert resp.status_code == 409


# ── Delete (soft) ─────────────────────────────────────────────────────────────

class TestDeleteDrug:
    def test_admin_soft_deletes_global_drug(self, admin_client, global_drug):
        resp = admin_client.delete(f"/api/v1/drugs/{global_drug.drug_id}")
        assert resp.status_code == 200
        # Deleted drug should not appear in search
        search = admin_client.get("/api/v1/drugs?q=Para")
        ids = [d["drug_id"] for d in search.json()["data"]]
        assert str(global_drug.drug_id) not in ids

    def test_doctor_cannot_delete_global_drug(self, client, global_drug):
        resp = client.delete(f"/api/v1/drugs/{global_drug.drug_id}")
        assert resp.status_code == 403

    def test_doctor_soft_deletes_own_clinic_drug(self, client, clinic_drug):
        resp = client.delete(f"/api/v1/drugs/{clinic_drug.drug_id}")
        assert resp.status_code == 200

    def test_delete_nonexistent_drug_returns_404(self, admin_client):
        from uuid import uuid4
        resp = admin_client.delete(f"/api/v1/drugs/{uuid4()}")
        assert resp.status_code == 404
