"""
Tests for the Allergy Management API.

Endpoints covered:
  POST   /api/v1/patients/{id}/allergies
  GET    /api/v1/patients/{id}/allergies
  GET    /api/v1/patients/{id}/allergies/{allergy_id}
  PATCH  /api/v1/patients/{id}/allergies/{allergy_id}
  DELETE /api/v1/patients/{id}/allergies/{allergy_id}?confirm=true
  POST   /api/v1/patients/{id}/allergies/check-drug
"""

import pytest

from tests.conftest import _create_patient

# ─── Helpers ──────────────────────────────────────────────────────────────────

BASE = "/api/v1"


def _allergy_url(patient_id: str) -> str:
    return f"{BASE}/patients/{patient_id}/allergies"


def _allergy_detail_url(patient_id: str, allergy_id: str) -> str:
    return f"{BASE}/patients/{patient_id}/allergies/{allergy_id}"


def _drug_check_url(patient_id: str) -> str:
    return f"{BASE}/patients/{patient_id}/allergies/check-drug"


def _create_allergy(client, patient_id: str, payload: dict | None = None) -> dict:
    """Create an allergy and return the response data dict."""
    default = {"allergen": "Penicillin", "severity": "Severe"}
    resp = client.post(_allergy_url(patient_id), json=payload or default)
    assert resp.status_code == 201, resp.json()
    return resp.json()["data"]


# ─── Create ───────────────────────────────────────────────────────────────────


class TestCreateAllergy:
    def test_minimal_payload(self, client):
        pid = _create_patient(client)
        allergy = _create_allergy(client, pid, {"allergen": "Sulfa", "severity": "Mild"})
        assert allergy["allergen"] == "Sulfa"
        assert allergy["severity"] == "Mild"
        assert allergy["is_life_threatening"] is False
        assert allergy["reaction_type"] is None

    def test_full_payload(self, client):
        pid = _create_patient(client)
        payload = {
            "allergen": "Latex",
            "severity": "Severe",
            "reaction_type": "Contact",
            "reaction": "Hives and swelling",
            "notes": "Carry EpiPen",
        }
        allergy = _create_allergy(client, pid, payload)
        assert allergy["reaction_type"] == "Contact"
        assert allergy["reaction"] == "Hives and swelling"
        assert allergy["notes"] == "Carry EpiPen"

    def test_life_threatening_severity(self, client):
        pid = _create_patient(client)
        allergy = _create_allergy(
            client, pid, {"allergen": "Penicillin", "severity": "Life-Threatening"}
        )
        assert allergy["severity"] == "Life-Threatening"
        assert allergy["is_life_threatening"] is True

    def test_all_reaction_types_valid(self, client):
        pid = _create_patient(client)
        for rtype in ("Drug", "Food", "Environmental", "Contact"):
            allergy = _create_allergy(
                client,
                pid,
                {"allergen": f"Allergen-{rtype}", "severity": "Mild", "reaction_type": rtype},
            )
            assert allergy["reaction_type"] == rtype

    def test_invalid_severity_rejected(self, client):
        pid = _create_patient(client)
        resp = client.post(
            _allergy_url(pid), json={"allergen": "Nuts", "severity": "EXTREME"}
        )
        assert resp.status_code == 422

    def test_invalid_reaction_type_rejected(self, client):
        pid = _create_patient(client)
        resp = client.post(
            _allergy_url(pid),
            json={"allergen": "Nuts", "severity": "Mild", "reaction_type": "Unknown"},
        )
        assert resp.status_code == 422

    def test_missing_allergen_rejected(self, client):
        pid = _create_patient(client)
        resp = client.post(_allergy_url(pid), json={"severity": "Mild"})
        assert resp.status_code == 422

    def test_unknown_patient_returns_404(self, client):
        resp = client.post(
            _allergy_url("00000000-0000-0000-0000-000000000001"),
            json={"allergen": "Nuts", "severity": "Mild"},
        )
        assert resp.status_code == 404


# ─── List ─────────────────────────────────────────────────────────────────────


class TestListAllergies:
    def test_empty_list(self, client):
        pid = _create_patient(client)
        resp = client.get(_allergy_url(pid))
        assert resp.status_code == 200
        assert resp.json()["data"] == []

    def test_life_threatening_sorted_first(self, client):
        pid = _create_patient(client)
        _create_allergy(client, pid, {"allergen": "Sulfa", "severity": "Mild"})
        _create_allergy(client, pid, {"allergen": "Latex", "severity": "Moderate"})
        _create_allergy(client, pid, {"allergen": "Penicillin", "severity": "Life-Threatening"})
        _create_allergy(client, pid, {"allergen": "Aspirin", "severity": "Severe"})

        resp = client.get(_allergy_url(pid))
        assert resp.status_code == 200
        allergies = resp.json()["data"]
        severities = [a["severity"] for a in allergies]
        assert severities == ["Life-Threatening", "Severe", "Moderate", "Mild"]

    def test_multiple_life_threatening_all_first(self, client):
        pid = _create_patient(client)
        _create_allergy(client, pid, {"allergen": "A", "severity": "Life-Threatening"})
        _create_allergy(client, pid, {"allergen": "B", "severity": "Mild"})
        _create_allergy(client, pid, {"allergen": "C", "severity": "Life-Threatening"})

        resp = client.get(_allergy_url(pid))
        data = resp.json()["data"]
        assert data[0]["severity"] == "Life-Threatening"
        assert data[1]["severity"] == "Life-Threatening"
        assert data[2]["severity"] == "Mild"

    def test_unknown_patient_returns_404(self, client):
        resp = client.get(_allergy_url("00000000-0000-0000-0000-000000000001"))
        assert resp.status_code == 404


# ─── Get single ───────────────────────────────────────────────────────────────


class TestGetAllergy:
    def test_get_existing(self, client):
        pid = _create_patient(client)
        created = _create_allergy(client, pid)
        resp = client.get(_allergy_detail_url(pid, created["allergy_id"]))
        assert resp.status_code == 200
        assert resp.json()["data"]["allergy_id"] == created["allergy_id"]

    def test_get_nonexistent_returns_404(self, client):
        pid = _create_patient(client)
        resp = client.get(
            _allergy_detail_url(pid, "00000000-0000-0000-0000-000000000002")
        )
        assert resp.status_code == 404

    def test_allergy_isolated_to_patient(self, client):
        """Allergy belonging to patient A is not visible under patient B."""
        pid_a = _create_patient(client)
        pid_b = _create_patient(
            client,
            {
                "first_name": "Jane",
                "last_name": "Doe",
                "date_of_birth": "1985-06-15",
                "gender": "Female",
                "clinic_id": "22222222-2222-2222-2222-222222222222",
                "contact_number": "+918888888888",
            },
        )
        allergy = _create_allergy(client, pid_a)
        resp = client.get(_allergy_detail_url(pid_b, allergy["allergy_id"]))
        assert resp.status_code == 404


# ─── Update ───────────────────────────────────────────────────────────────────


class TestUpdateAllergy:
    def test_partial_update_severity(self, client):
        pid = _create_patient(client)
        allergy = _create_allergy(client, pid, {"allergen": "Penicillin", "severity": "Mild"})
        resp = client.patch(
            _allergy_detail_url(pid, allergy["allergy_id"]),
            json={"severity": "Life-Threatening"},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["severity"] == "Life-Threatening"
        assert data["is_life_threatening"] is True
        assert data["allergen"] == "Penicillin"  # unchanged

    def test_add_reaction_type(self, client):
        pid = _create_patient(client)
        allergy = _create_allergy(client, pid)
        resp = client.patch(
            _allergy_detail_url(pid, allergy["allergy_id"]),
            json={"reaction_type": "Drug"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["reaction_type"] == "Drug"

    def test_update_notes(self, client):
        pid = _create_patient(client)
        allergy = _create_allergy(client, pid)
        resp = client.patch(
            _allergy_detail_url(pid, allergy["allergy_id"]),
            json={"notes": "Hospitalised in 2022"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["notes"] == "Hospitalised in 2022"

    def test_invalid_severity_rejected(self, client):
        pid = _create_patient(client)
        allergy = _create_allergy(client, pid)
        resp = client.patch(
            _allergy_detail_url(pid, allergy["allergy_id"]),
            json={"severity": "FATAL"},
        )
        assert resp.status_code == 422


# ─── Delete ───────────────────────────────────────────────────────────────────


class TestDeleteAllergy:
    def test_delete_without_confirm_returns_400(self, client):
        pid = _create_patient(client)
        allergy = _create_allergy(client, pid)
        resp = client.delete(_allergy_detail_url(pid, allergy["allergy_id"]))
        assert resp.status_code == 400
        assert "confirm" in resp.json()["error"]["message"].lower()

    def test_delete_with_confirm_false_returns_400(self, client):
        pid = _create_patient(client)
        allergy = _create_allergy(client, pid)
        resp = client.delete(
            _allergy_detail_url(pid, allergy["allergy_id"]) + "?confirm=false"
        )
        assert resp.status_code == 400

    def test_delete_with_confirm_true_succeeds(self, client):
        pid = _create_patient(client)
        allergy = _create_allergy(client, pid)
        resp = client.delete(
            _allergy_detail_url(pid, allergy["allergy_id"]) + "?confirm=true"
        )
        assert resp.status_code == 200
        # Subsequent GET must 404
        resp2 = client.get(_allergy_detail_url(pid, allergy["allergy_id"]))
        assert resp2.status_code == 404

    def test_delete_nonexistent_returns_404(self, client):
        pid = _create_patient(client)
        resp = client.delete(
            _allergy_detail_url(pid, "00000000-0000-0000-0000-000000000003") + "?confirm=true"
        )
        assert resp.status_code == 404


# ─── Drug-allergy check ───────────────────────────────────────────────────────


class TestDrugAllergyCheck:
    def test_no_conflict(self, client):
        pid = _create_patient(client)
        _create_allergy(client, pid, {"allergen": "Sulfa", "severity": "Moderate"})
        resp = client.post(_drug_check_url(pid), json={"drug_name": "Amoxicillin"})
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["has_conflict"] is False
        assert data["conflicts"] == []

    def test_conflict_found_exact_match(self, client):
        pid = _create_patient(client)
        _create_allergy(client, pid, {"allergen": "Penicillin", "severity": "Severe"})
        resp = client.post(_drug_check_url(pid), json={"drug_name": "Penicillin"})
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["has_conflict"] is True
        assert len(data["conflicts"]) == 1
        assert data["conflicts"][0]["allergen"] == "Penicillin"

    def test_conflict_found_case_insensitive(self, client):
        pid = _create_patient(client)
        _create_allergy(client, pid, {"allergen": "Penicillin", "severity": "Severe"})
        resp = client.post(_drug_check_url(pid), json={"drug_name": "penicillin"})
        assert resp.status_code == 200
        assert resp.json()["data"]["has_conflict"] is True

    def test_conflict_found_partial_match(self, client):
        """'Penicillin G' allergen should match drug_name 'Penicillin'."""
        pid = _create_patient(client)
        _create_allergy(client, pid, {"allergen": "Penicillin G", "severity": "Severe"})
        resp = client.post(_drug_check_url(pid), json={"drug_name": "Penicillin"})
        assert resp.status_code == 200
        assert resp.json()["data"]["has_conflict"] is True

    def test_life_threatening_conflict_flagged(self, client):
        pid = _create_patient(client)
        _create_allergy(
            client, pid, {"allergen": "Penicillin", "severity": "Life-Threatening"}
        )
        resp = client.post(_drug_check_url(pid), json={"drug_name": "Penicillin"})
        assert resp.status_code == 200
        conflict = resp.json()["data"]["conflicts"][0]
        assert conflict["is_life_threatening"] is True

    def test_conflicts_sorted_life_threatening_first(self, client):
        pid = _create_patient(client)
        _create_allergy(client, pid, {"allergen": "Penicillin V", "severity": "Mild"})
        _create_allergy(
            client, pid, {"allergen": "Penicillin G", "severity": "Life-Threatening"}
        )
        resp = client.post(_drug_check_url(pid), json={"drug_name": "Penicillin"})
        assert resp.status_code == 200
        conflicts = resp.json()["data"]["conflicts"]
        assert conflicts[0]["severity"] == "Life-Threatening"
        assert conflicts[1]["severity"] == "Mild"

    def test_empty_drug_name_rejected(self, client):
        pid = _create_patient(client)
        resp = client.post(_drug_check_url(pid), json={"drug_name": ""})
        assert resp.status_code == 422

    def test_unknown_patient_returns_404(self, client):
        resp = client.post(
            _drug_check_url("00000000-0000-0000-0000-000000000001"),
            json={"drug_name": "Penicillin"},
        )
        assert resp.status_code == 404
