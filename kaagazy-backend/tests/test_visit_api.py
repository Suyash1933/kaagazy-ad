"""Integration tests for all 5 Visit CRUD endpoints + PR-A3/A4/A5 audit coverage.

Endpoints under test:
  POST   /api/v1/visits
  PATCH  /api/v1/visits/{visit_id}
  POST   /api/v1/visits/{visit_id}/finalize
  GET    /api/v1/patients/{patient_id}/visits
  GET    /api/v1/visits/{visit_id}/summary

Design note on fixtures:
  Tests that call Doctor-only endpoints (finalize) use `doctor_client` exclusively
  for ALL requests in that test (including patient/visit creation).  Using both
  `client` and `doctor_client` in the same test causes fixture ordering issues
  where one fixture's dependency-override overwrites the other.
  `client` (role='') is used only in tests that specifically verify non-Doctor
  behaviour (403 checks) or in pure-read tests (patient audit).
"""

from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import CurrentUser, get_current_user
from app.core.compliance_audit import ComplianceAuditLog
from app.core.db import get_db
from app.main import app
from app.modules.visit.models import Visit
from app.modules.visit.schemas import VisitStatus
from tests.conftest import MOCK_USER_ID, TestingSessionLocal, _create_patient, TEST_CLINIC_A_ID


# ─── Doctor-role client fixture ───────────────────────────────────────────────


@pytest.fixture
def doctor_client(db_session, seed_mock_doctor):
    """Standalone client whose current-user has role='Doctor'."""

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


def _create_visit(dc, patient_id: str, extras: dict = None) -> dict:
    payload = {
        "patient_id": patient_id,
        "doctor_id": str(MOCK_USER_ID),
        "visit_date": "2026-02-14T10:30:00Z",
    }
    if extras:
        payload.update(extras)
    return dc.post("/api/v1/visits", json=payload)


def _visit_id(resp) -> str:
    return resp.json()["data"]["visit"]["visit_id"]


def _compliance_entries(action: str = None):
    """Return compliance audit rows (optionally filtered by action)."""
    sess = TestingSessionLocal()
    try:
        q = sess.query(ComplianceAuditLog)
        if action:
            q = q.filter_by(action=action)
        return q.all()
    finally:
        sess.close()


# ═════════════════════════════════════════════════════════════════════════════
# POST /api/v1/visits
# ═════════════════════════════════════════════════════════════════════════════


class TestCreateVisit:
    def test_201_visit_without_vitals(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = _create_visit(doctor_client, pid)
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert data["visit"]["status"] == "Draft"
        assert data["vitals"] is None

    def test_status_always_forced_to_draft(self, doctor_client):
        """Server ignores any caller-supplied status — always Draft."""
        pid = _create_patient(doctor_client)
        resp = _create_visit(doctor_client, pid, {"status": "Finalized"})
        assert resp.status_code == 201
        assert resp.json()["data"]["visit"]["status"] == "Draft"

    def test_201_with_inline_vitals(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = _create_visit(doctor_client, pid, {
            "vitals": {
                "weight": "70.0",
                "weight_unit": "kg",
                "height": "175.0",
                "height_unit": "cm",
            }
        })
        assert resp.status_code == 201
        vitals = resp.json()["data"]["vitals"]
        assert vitals is not None
        assert vitals["bmi"] is not None
        # 70 / 1.75² ≈ 22.9
        assert 22.0 < float(vitals["bmi"]) < 24.0

    def test_bmi_computed_lbs_inches(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = _create_visit(doctor_client, pid, {
            "vitals": {
                "weight": "154.0",
                "weight_unit": "lbs",
                "height": "67.0",
                "height_unit": "inches",
            }
        })
        assert resp.status_code == 201
        bmi = float(resp.json()["data"]["vitals"]["bmi"])
        assert 22.0 < bmi < 26.0

    def test_visit_id_is_uuid(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = _create_visit(doctor_client, pid)
        UUID(_visit_id(resp))  # must not raise

    def test_sync_version_seeded_to_1(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = _create_visit(doctor_client, pid)
        assert resp.json()["data"]["visit"]["sync_version"] == 1

    def test_all_soap_fields_stored(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = _create_visit(doctor_client, pid, {
            "chief_complaint": "Persistent headache",
            "history_present_illness": "3-day frontal pain",
            "physical_examination": "Normal neuro exam",
            "assessment": "Tension headache",
            "plan": "Ibuprofen 400mg TID",
            "note_soap": "S:HA. O:Normal. A:THA. P:NSAIDs.",
        })
        assert resp.status_code == 201
        v = resp.json()["data"]["visit"]
        assert v["chief_complaint"] == "Persistent headache"
        assert v["assessment"] == "Tension headache"
        assert v["note_soap"] == "S:HA. O:Normal. A:THA. P:NSAIDs."

    def test_follow_up_date_stored(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = _create_visit(doctor_client, pid, {"follow_up_date": "2026-03-01"})
        assert resp.json()["data"]["visit"]["follow_up_date"] == "2026-03-01"

    def test_ai_generated_flag(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = _create_visit(doctor_client, pid, {"ai_generated": True})
        assert resp.json()["data"]["visit"]["ai_generated"] is True

    def test_response_contains_doctor_id(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = _create_visit(doctor_client, pid)
        assert resp.json()["data"]["visit"]["doctor_id"] == str(MOCK_USER_ID)

    def test_404_unknown_patient(self, doctor_client):
        resp = _create_visit(doctor_client, str(uuid4()))
        assert resp.status_code == 404
        assert "Patient not found" in resp.json()["error"]["message"]

    def test_422_unknown_doctor_id(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = doctor_client.post("/api/v1/visits", json={
            "patient_id": pid,
            "doctor_id": str(uuid4()),
            "visit_date": "2026-02-14T10:30:00Z",
        })
        assert resp.status_code == 422

    def test_422_missing_patient_id(self, doctor_client):
        resp = doctor_client.post("/api/v1/visits", json={
            "doctor_id": str(MOCK_USER_ID),
            "visit_date": "2026-02-14T10:30:00Z",
        })
        assert resp.status_code == 422

    def test_422_missing_doctor_id(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = doctor_client.post("/api/v1/visits", json={
            "patient_id": pid,
            "visit_date": "2026-02-14T10:30:00Z",
        })
        assert resp.status_code == 422

    def test_422_missing_visit_date(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = doctor_client.post("/api/v1/visits", json={
            "patient_id": pid,
            "doctor_id": str(MOCK_USER_ID),
        })
        assert resp.status_code == 422

    def test_vitals_spo2_out_of_range_rejected(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = _create_visit(doctor_client, pid, {"vitals": {"oxygen_saturation": 150}})
        assert resp.status_code == 422

    def test_vitals_heart_rate_out_of_range_rejected(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = _create_visit(doctor_client, pid, {"vitals": {"heart_rate": 999}})
        assert resp.status_code == 422

    def test_vitals_bp_systolic_out_of_range_rejected(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = _create_visit(doctor_client, pid, {"vitals": {"blood_pressure_systolic": 500}})
        assert resp.status_code == 422

    def test_compliance_audit_insert_written(self, doctor_client):
        pid = _create_patient(doctor_client)
        _create_visit(doctor_client, pid)
        entries = _compliance_entries(action="INSERT")
        assert len(entries) >= 1
        assert entries[-1].table_name == "visits"
        assert entries[-1].success is True

    def test_vitals_no_weight_height_bmi_is_null(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = _create_visit(doctor_client, pid, {"vitals": {"heart_rate": 72}})
        assert resp.status_code == 201
        assert resp.json()["data"]["vitals"]["bmi"] is None


# ═════════════════════════════════════════════════════════════════════════════
# PATCH /api/v1/visits/{visit_id}
# ═════════════════════════════════════════════════════════════════════════════


class TestPatchVisitSoap:
    def test_200_updates_assessment(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        resp = doctor_client.patch(f"/api/v1/visits/{vid}", json={"assessment": "Bronchitis"})
        assert resp.status_code == 200
        assert resp.json()["data"]["assessment"] == "Bronchitis"

    def test_200_updates_multiple_soap_fields(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        resp = doctor_client.patch(f"/api/v1/visits/{vid}", json={
            "chief_complaint": "Chest pain",
            "history_present_illness": "3-day substernal pain",
            "physical_examination": "Normal breath sounds",
            "assessment": "MSK chest pain",
            "plan": "NSAIDs, rest",
            "note_soap": "S:CP. O:Normal. A:MSK. P:NSAIDs.",
        })
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["chief_complaint"] == "Chest pain"
        assert data["plan"] == "NSAIDs, rest"

    def test_sync_version_incremented_on_each_patch(self, doctor_client):
        pid = _create_patient(doctor_client)
        create_resp = _create_visit(doctor_client, pid)
        vid = _visit_id(create_resp)
        v1 = create_resp.json()["data"]["visit"]["sync_version"]

        resp1 = doctor_client.patch(f"/api/v1/visits/{vid}", json={"assessment": "Pass 1"})
        v2 = resp1.json()["data"]["sync_version"]
        assert v2 == v1 + 1

        resp2 = doctor_client.patch(f"/api/v1/visits/{vid}", json={"assessment": "Pass 2"})
        v3 = resp2.json()["data"]["sync_version"]
        assert v3 == v2 + 1

    def test_400_empty_patch_body(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        resp = doctor_client.patch(f"/api/v1/visits/{vid}", json={})
        assert resp.status_code == 400
        assert "No fields" in resp.json()["error"]["message"]

    def test_404_unknown_visit(self, doctor_client):
        resp = doctor_client.patch(f"/api/v1/visits/{uuid4()}", json={"assessment": "Test"})
        assert resp.status_code == 404

    def test_409_patch_finalized_visit(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        doctor_client.post(f"/api/v1/visits/{vid}/finalize")
        resp = doctor_client.patch(f"/api/v1/visits/{vid}", json={"assessment": "Post-final"})
        assert resp.status_code == 409
        assert "finalized" in resp.json()["error"]["message"].lower()

    # ── PR-A3: Optimistic lock / sync conflict ─────────────────────────────

    def test_409_sync_conflict_wrong_version(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        # Visit has sync_version=1; send wrong version
        resp = doctor_client.patch(f"/api/v1/visits/{vid}", json={
            "assessment": "Concurrent edit",
            "sync_version": 99,
        })
        assert resp.status_code == 409
        assert "Sync conflict" in resp.json()["error"]["message"]

    def test_409_conflict_detail_contains_versions(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        resp = doctor_client.patch(f"/api/v1/visits/{vid}", json={
            "assessment": "Test",
            "sync_version": 42,
        })
        msg = resp.json()["error"]["message"]
        assert "42" in msg   # client version
        assert "1" in msg    # server version

    def test_200_correct_sync_version_passes(self, doctor_client):
        pid = _create_patient(doctor_client)
        create_resp = _create_visit(doctor_client, pid)
        vid = _visit_id(create_resp)
        version = create_resp.json()["data"]["visit"]["sync_version"]
        resp = doctor_client.patch(f"/api/v1/visits/{vid}", json={
            "assessment": "OK",
            "sync_version": version,
        })
        assert resp.status_code == 200

    def test_200_omitting_sync_version_skips_conflict_check(self, doctor_client):
        """Backward compat: clients that don't send sync_version are never blocked."""
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        resp = doctor_client.patch(f"/api/v1/visits/{vid}", json={"chief_complaint": "Headache"})
        assert resp.status_code == 200

    def test_conflict_writes_compliance_audit_success_false(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        doctor_client.patch(f"/api/v1/visits/{vid}", json={
            "assessment": "Conflict",
            "sync_version": 99,
        })
        conflict_entries = _compliance_entries(action="CONFLICT")
        assert any(not e.success for e in conflict_entries)

    def test_patch_updates_last_synced_at(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        resp = doctor_client.patch(f"/api/v1/visits/{vid}", json={"assessment": "Check sync"})
        assert resp.json()["data"]["last_synced_at"] is not None

    def test_patch_follow_up_date(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        resp = doctor_client.patch(f"/api/v1/visits/{vid}", json={"follow_up_date": "2026-05-15"})
        assert resp.status_code == 200
        assert resp.json()["data"]["follow_up_date"] == "2026-05-15"

    def test_compliance_audit_update_written(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        doctor_client.patch(f"/api/v1/visits/{vid}", json={"assessment": "Audit test"})
        entries = _compliance_entries(action="UPDATE")
        assert len(entries) >= 1
        assert entries[-1].success is True


# ═════════════════════════════════════════════════════════════════════════════
# POST /api/v1/visits/{visit_id}/finalize
# ═════════════════════════════════════════════════════════════════════════════


class TestFinalizeVisit:
    def test_200_doctor_finalizes_draft(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        resp = doctor_client.post(f"/api/v1/visits/{vid}/finalize")
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["status"] == "Finalized"
        assert data["finalized_at"] is not None
        assert data["finalized_by"] == str(MOCK_USER_ID)

    def test_403_non_doctor_cannot_finalize(self, client):
        """client fixture has role='' — must be rejected before any DB lookup."""
        resp = client.post(f"/api/v1/visits/{uuid4()}/finalize")
        assert resp.status_code == 403
        assert resp.json()["error"]["message"]  # non-empty forbidden message

    def test_404_unknown_visit_id(self, doctor_client):
        resp = doctor_client.post(f"/api/v1/visits/{uuid4()}/finalize")
        assert resp.status_code == 404

    def test_409_already_finalized(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        doctor_client.post(f"/api/v1/visits/{vid}/finalize")
        resp = doctor_client.post(f"/api/v1/visits/{vid}/finalize")
        assert resp.status_code == 409
        assert "already finalized" in resp.json()["error"]["message"].lower()

    def test_409_cannot_finalize_cancelled_visit(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid_str = _visit_id(_create_visit(doctor_client, pid))
        vid = UUID(vid_str)
        # Manually cancel the visit
        sess = TestingSessionLocal()
        try:
            v = sess.query(Visit).filter(Visit.visit_id == vid).first()
            v.status = VisitStatus.CANCELLED
            sess.commit()
        finally:
            sess.close()
        resp = doctor_client.post(f"/api/v1/visits/{vid_str}/finalize")
        assert resp.status_code == 409
        assert "cancelled" in resp.json()["error"]["message"].lower()

    def test_finalized_visit_status_is_immutable_via_patch(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        doctor_client.post(f"/api/v1/visits/{vid}/finalize")
        resp = doctor_client.patch(f"/api/v1/visits/{vid}", json={"plan": "Attempted change"})
        assert resp.status_code == 409

    def test_compliance_audit_finalize_written(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        doctor_client.post(f"/api/v1/visits/{vid}/finalize")
        entries = _compliance_entries(action="FINALIZE")
        assert len(entries) >= 1
        assert entries[-1].success is True


# ═════════════════════════════════════════════════════════════════════════════
# GET /api/v1/patients/{patient_id}/visits
# ═════════════════════════════════════════════════════════════════════════════


class TestGetPatientVisits:
    def test_200_empty_list_for_new_patient(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = doctor_client.get(f"/api/v1/patients/{pid}/visits")
        assert resp.status_code == 200
        body = resp.json()["data"]
        assert body["visits"] == []
        assert body["meta"]["total"] == 0

    def test_returns_all_visits_for_patient(self, doctor_client):
        pid = _create_patient(doctor_client)
        for _ in range(3):
            _create_visit(doctor_client, pid)
        resp = doctor_client.get(f"/api/v1/patients/{pid}/visits")
        assert resp.json()["data"]["meta"]["total"] == 3

    def test_visits_ordered_desc_by_date(self, doctor_client):
        pid = _create_patient(doctor_client)
        _create_visit(doctor_client, pid, {"visit_date": "2026-01-01T10:00:00Z"})
        _create_visit(doctor_client, pid, {"visit_date": "2026-03-01T10:00:00Z"})
        _create_visit(doctor_client, pid, {"visit_date": "2026-02-01T10:00:00Z"})
        resp = doctor_client.get(f"/api/v1/patients/{pid}/visits")
        dates = [v["visit_date"] for v in resp.json()["data"]["visits"]]
        assert dates == sorted(dates, reverse=True)

    def test_pagination_page_1(self, doctor_client):
        pid = _create_patient(doctor_client)
        for i in range(5):
            _create_visit(doctor_client, pid, {"visit_date": f"2026-0{i+1}-01T10:00:00Z"})
        resp = doctor_client.get(f"/api/v1/patients/{pid}/visits?page=1&page_size=3")
        body = resp.json()["data"]
        assert len(body["visits"]) == 3
        assert body["meta"]["total"] == 5
        assert body["meta"]["page"] == 1
        assert body["meta"]["page_size"] == 3

    def test_pagination_page_2(self, doctor_client):
        pid = _create_patient(doctor_client)
        for i in range(5):
            _create_visit(doctor_client, pid, {"visit_date": f"2026-0{i+1}-01T10:00:00Z"})
        resp = doctor_client.get(f"/api/v1/patients/{pid}/visits?page=2&page_size=3")
        assert len(resp.json()["data"]["visits"]) == 2

    def test_default_page_size_is_20(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = doctor_client.get(f"/api/v1/patients/{pid}/visits")
        assert resp.json()["data"]["meta"]["page_size"] == 20

    def test_default_page_is_1(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = doctor_client.get(f"/api/v1/patients/{pid}/visits")
        assert resp.json()["data"]["meta"]["page"] == 1

    def test_page_size_max_100_enforced(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = doctor_client.get(f"/api/v1/patients/{pid}/visits?page_size=200")
        assert resp.status_code == 422

    def test_page_zero_rejected(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = doctor_client.get(f"/api/v1/patients/{pid}/visits?page=0")
        assert resp.status_code == 422

    def test_page_size_zero_rejected(self, doctor_client):
        pid = _create_patient(doctor_client)
        resp = doctor_client.get(f"/api/v1/patients/{pid}/visits?page_size=0")
        assert resp.status_code == 422

    def test_404_unknown_patient(self, doctor_client):
        resp = doctor_client.get(f"/api/v1/patients/{uuid4()}/visits")
        assert resp.status_code == 404

    def test_visits_from_different_patients_not_mixed(self, doctor_client):
        pid_a = _create_patient(doctor_client)
        pid_b = _create_patient(doctor_client, data={
            "first_name": "Jane", "last_name": "Smith",
            "date_of_birth": "1985-06-15", "gender": "Female",
            "clinic_id": "22222222-2222-2222-2222-222222222222",
            "contact_number": "+918888888888",
        })
        _create_visit(doctor_client, pid_a)
        _create_visit(doctor_client, pid_a)
        _create_visit(doctor_client, pid_b)
        resp = doctor_client.get(f"/api/v1/patients/{pid_a}/visits")
        assert resp.json()["data"]["meta"]["total"] == 2

    def test_compliance_select_audit_written(self, doctor_client):
        pid = _create_patient(doctor_client)
        doctor_client.get(f"/api/v1/patients/{pid}/visits")
        entries = _compliance_entries(action="SELECT")
        assert any(e.table_name == "visits" for e in entries)


# ═════════════════════════════════════════════════════════════════════════════
# GET /api/v1/visits/{visit_id}/summary
# ═════════════════════════════════════════════════════════════════════════════


class TestGetVisitSummary:
    def test_200_no_soap_returns_default_message(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        resp = doctor_client.get(f"/api/v1/visits/{vid}/summary")
        assert resp.status_code == 200
        assert resp.json()["data"]["soap_summary"] == "No SOAP notes recorded."
        assert resp.json()["data"]["vitals_summary"] is None

    def test_200_soap_summary_contains_fields(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid, {
            "chief_complaint": "Shortness of breath",
            "assessment": "Asthma exacerbation",
            "plan": "Salbutamol nebulisation",
        }))
        resp = doctor_client.get(f"/api/v1/visits/{vid}/summary")
        assert resp.status_code == 200
        soap = resp.json()["data"]["soap_summary"]
        assert "Chief Complaint:" in soap
        assert "Shortness of breath" in soap
        assert "Assessment:" in soap

    def test_200_with_vitals_summary(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid, {
            "vitals": {
                "blood_pressure_systolic": 130,
                "blood_pressure_diastolic": 85,
                "heart_rate": 80,
                "oxygen_saturation": 97,
            }
        }))
        resp = doctor_client.get(f"/api/v1/visits/{vid}/summary")
        vs = resp.json()["data"]["vitals_summary"]
        assert vs is not None
        assert "130/85" in vs
        assert "80 bpm" in vs

    def test_response_contains_visit_id(self, doctor_client):
        pid = _create_patient(doctor_client)
        create_resp = _create_visit(doctor_client, pid)
        vid = _visit_id(create_resp)
        resp = doctor_client.get(f"/api/v1/visits/{vid}/summary")
        assert resp.json()["data"]["visit_id"] == vid

    def test_response_contains_patient_id(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        resp = doctor_client.get(f"/api/v1/visits/{vid}/summary")
        assert resp.json()["data"]["patient_id"] == pid

    def test_status_reflected_in_summary(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        resp = doctor_client.get(f"/api/v1/visits/{vid}/summary")
        assert resp.json()["data"]["status"] == "Draft"

    def test_finalized_status_in_summary(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        doctor_client.post(f"/api/v1/visits/{vid}/finalize")
        resp = doctor_client.get(f"/api/v1/visits/{vid}/summary")
        assert resp.json()["data"]["status"] == "Finalized"

    def test_404_unknown_visit(self, doctor_client):
        resp = doctor_client.get(f"/api/v1/visits/{uuid4()}/summary")
        assert resp.status_code == 404

    def test_compliance_select_audit_written(self, doctor_client):
        pid = _create_patient(doctor_client)
        vid = _visit_id(_create_visit(doctor_client, pid))
        doctor_client.get(f"/api/v1/visits/{vid}/summary")
        entries = _compliance_entries(action="SELECT")
        assert any(e.table_name == "visits" for e in entries)


# ═════════════════════════════════════════════════════════════════════════════
# PR-A5: Patient SELECT audit (GET /patients/{id})
# ═════════════════════════════════════════════════════════════════════════════


class TestPatientSelectAudit:
    def test_get_patient_writes_select_audit(self, client):
        pid = _create_patient(client)
        client.get(f"/api/v1/patients/{pid}")
        entries = _compliance_entries(action="SELECT")
        assert any(e.table_name == "patients" for e in entries)

    def test_get_patient_select_audit_has_patient_id(self, client):
        pid = _create_patient(client)
        client.get(f"/api/v1/patients/{pid}")
        entries = _compliance_entries(action="SELECT")
        patient_entries = [
            e for e in entries
            if e.table_name == "patients" and e.record_id is not None
        ]
        assert any(str(e.record_id) == pid for e in patient_entries)

    def test_list_patients_writes_select_audit(self, client):
        _create_patient(client)
        client.get("/api/v1/patients")
        entries = _compliance_entries(action="SELECT")
        assert any(e.table_name == "patients" for e in entries)

    def test_list_patients_audit_has_meta_in_changes(self, client):
        _create_patient(client)
        client.get("/api/v1/patients?skip=0&limit=10")
        entries = _compliance_entries(action="SELECT")
        list_entries = [
            e for e in entries
            if e.table_name == "patients" and e.changes is not None and "limit" in e.changes
        ]
        assert len(list_entries) >= 1
        assert list_entries[-1].changes["limit"] == 10
