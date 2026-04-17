"""Tests for PR-9: visit_type, subjective, objective fields.

Coverage:
  1. VisitType enum — all valid values, invalid rejected
  2. Schema — VisitWithVitalsCreate, SoapPatchUpdate, VisitResponse
  3. Helper — _format_soap_summary subjective/objective sections + fallback logic
  4. API  — POST /visits, PATCH /visits/{id}, GET summary, GET history
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, get_current_user
from app.core.db import get_db
from app.main import app
from app.modules.visit.schemas import (
    SoapPatchUpdate,
    VisitResponse,
    VisitType,
    VisitWithVitalsCreate,
)
from app.modules.visit.service import _format_soap_summary
from tests.conftest import MOCK_USER_ID, TestingSessionLocal, _create_patient, TEST_CLINIC_A_ID


# ─── Doctor client fixture ────────────────────────────────────────────────────

@pytest.fixture
def dc(db_session):
    """Doctor-role test client."""
    def _db():
        yield db_session

    def _user():
        return CurrentUser(user_id=MOCK_USER_ID, email="doc@test.com", role="Doctor", clinic_id=TEST_CLINIC_A_ID)

    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[get_current_user] = _user
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ─── Shared helpers ───────────────────────────────────────────────────────────

def _post_visit(dc, pid: str, extras: dict = None) -> dict:
    payload = {
        "patient_id": pid,
        "doctor_id": str(MOCK_USER_ID),
        "visit_date": "2026-03-01T09:00:00Z",
    }
    if extras:
        payload.update(extras)
    return dc.post("/api/v1/visits", json=payload)


def _visit_data(resp) -> dict:
    return resp.json()["data"]["visit"]


def _vid(resp) -> str:
    return _visit_data(resp)["visit_id"]


# ══════════════════════════════════════════════════════════════════════════════
# 1. VisitType enum
# ══════════════════════════════════════════════════════════════════════════════

class TestVisitTypeEnum:
    def test_opd_value(self):
        assert VisitType.OPD == "OPD"

    def test_ipd_value(self):
        assert VisitType.IPD == "IPD"

    def test_emergency_value(self):
        assert VisitType.EMERGENCY == "Emergency"

    def test_follow_up_value(self):
        assert VisitType.FOLLOW_UP == "Follow-up"

    def test_teleconsult_value(self):
        assert VisitType.TELECONSULT == "Teleconsult"

    def test_all_five_members(self):
        assert len(VisitType) == 5

    def test_is_str_enum(self):
        assert isinstance(VisitType.OPD, str)


# ══════════════════════════════════════════════════════════════════════════════
# 2. Schema — VisitWithVitalsCreate
# ══════════════════════════════════════════════════════════════════════════════

class TestVisitWithVitalsCreatePR9:
    BASE = {
        "patient_id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        "doctor_id": "11111111-1111-1111-1111-111111111111",
        "visit_date": "2026-03-01T10:00:00Z",
    }

    def test_visit_type_defaults_to_none(self):
        schema = VisitWithVitalsCreate(**self.BASE)
        assert schema.visit_type is None

    def test_visit_type_opd_accepted(self):
        schema = VisitWithVitalsCreate(**self.BASE, visit_type="OPD")
        assert schema.visit_type == VisitType.OPD

    def test_visit_type_ipd_accepted(self):
        schema = VisitWithVitalsCreate(**self.BASE, visit_type="IPD")
        assert schema.visit_type == VisitType.IPD

    def test_visit_type_emergency_accepted(self):
        schema = VisitWithVitalsCreate(**self.BASE, visit_type="Emergency")
        assert schema.visit_type == VisitType.EMERGENCY

    def test_visit_type_followup_accepted(self):
        schema = VisitWithVitalsCreate(**self.BASE, visit_type="Follow-up")
        assert schema.visit_type == VisitType.FOLLOW_UP

    def test_visit_type_teleconsult_accepted(self):
        schema = VisitWithVitalsCreate(**self.BASE, visit_type="Teleconsult")
        assert schema.visit_type == VisitType.TELECONSULT

    def test_invalid_visit_type_rejected(self):
        with pytest.raises(Exception):
            VisitWithVitalsCreate(**self.BASE, visit_type="INVALID")

    def test_subjective_defaults_to_none(self):
        schema = VisitWithVitalsCreate(**self.BASE)
        assert schema.subjective is None

    def test_subjective_accepted(self):
        schema = VisitWithVitalsCreate(**self.BASE, subjective="Patient reports fever")
        assert schema.subjective == "Patient reports fever"

    def test_objective_defaults_to_none(self):
        schema = VisitWithVitalsCreate(**self.BASE)
        assert schema.objective is None

    def test_objective_accepted(self):
        schema = VisitWithVitalsCreate(**self.BASE, objective="Temp 38.5°C, lungs clear")
        assert schema.objective == "Temp 38.5°C, lungs clear"

    def test_all_three_new_fields_together(self):
        schema = VisitWithVitalsCreate(
            **self.BASE,
            visit_type="OPD",
            subjective="Cough for 3 days",
            objective="Clear chest, no wheeze",
        )
        assert schema.visit_type == VisitType.OPD
        assert schema.subjective == "Cough for 3 days"
        assert schema.objective == "Clear chest, no wheeze"

    def test_backward_compat_no_new_fields(self):
        """Existing clients that send none of the new fields still work."""
        schema = VisitWithVitalsCreate(**self.BASE)
        assert schema.visit_type is None
        assert schema.subjective is None
        assert schema.objective is None


# ══════════════════════════════════════════════════════════════════════════════
# 3. Schema — SoapPatchUpdate
# ══════════════════════════════════════════════════════════════════════════════

class TestSoapPatchUpdatePR9:
    def test_visit_type_patchable(self):
        schema = SoapPatchUpdate(visit_type="IPD")
        assert schema.visit_type == VisitType.IPD

    def test_visit_type_defaults_none(self):
        assert SoapPatchUpdate().visit_type is None

    def test_invalid_visit_type_rejected(self):
        with pytest.raises(Exception):
            SoapPatchUpdate(visit_type="WARD")

    def test_subjective_patchable(self):
        schema = SoapPatchUpdate(subjective="Updated symptoms")
        assert schema.subjective == "Updated symptoms"

    def test_subjective_defaults_none(self):
        assert SoapPatchUpdate().subjective is None

    def test_objective_patchable(self):
        schema = SoapPatchUpdate(objective="Updated exam findings")
        assert schema.objective == "Updated exam findings"

    def test_objective_defaults_none(self):
        assert SoapPatchUpdate().objective is None

    def test_patch_all_three_together(self):
        schema = SoapPatchUpdate(
            visit_type="Emergency",
            subjective="Chest pain",
            objective="BP 160/100, ECG normal",
        )
        assert schema.visit_type == VisitType.EMERGENCY
        assert schema.subjective == "Chest pain"
        assert schema.objective == "BP 160/100, ECG normal"

    def test_model_dump_excludes_none_by_default(self):
        """Only supplied fields appear when exclude_none=True."""
        schema = SoapPatchUpdate(subjective="Fever")
        dumped = schema.model_dump(exclude_none=True, exclude={"sync_version"})
        assert "subjective" in dumped
        assert "objective" not in dumped
        assert "visit_type" not in dumped


# ══════════════════════════════════════════════════════════════════════════════
# 4. Schema — VisitResponse backward compat
# ══════════════════════════════════════════════════════════════════════════════

class TestVisitResponsePR9:
    BASE = {
        "visit_id": "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
        "patient_id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        "doctor_id": "11111111-1111-1111-1111-111111111111",
        "visit_date": "2026-03-01T10:00:00Z",
        "status": "Draft",
        "created_at": "2026-03-01T10:00:00Z",
        "updated_at": "2026-03-01T10:00:00Z",
    }

    def test_new_fields_default_none_for_old_visits(self):
        resp = VisitResponse(**self.BASE)
        assert resp.visit_type is None
        assert resp.subjective is None
        assert resp.objective is None

    def test_visit_type_populated(self):
        resp = VisitResponse(**self.BASE, visit_type="OPD")
        assert resp.visit_type == VisitType.OPD

    def test_subjective_populated(self):
        resp = VisitResponse(**self.BASE, subjective="Patient feels unwell")
        assert resp.subjective == "Patient feels unwell"

    def test_objective_populated(self):
        resp = VisitResponse(**self.BASE, objective="Temp 37.2°C")
        assert resp.objective == "Temp 37.2°C"


# ══════════════════════════════════════════════════════════════════════════════
# 5. Helper — _format_soap_summary with subjective / objective
# ══════════════════════════════════════════════════════════════════════════════

class FakeVisitSoap:
    """Minimal stub for _format_soap_summary."""
    def __init__(self, **kwargs):
        defaults = dict(
            chief_complaint=None, subjective=None, objective=None,
            history_present_illness=None, physical_examination=None,
            assessment=None, plan=None, note_soap=None,
        )
        defaults.update(kwargs)
        for k, v in defaults.items():
            setattr(self, k, v)


class TestFormatSoapSummaryPR9:
    def test_subjective_section_shown(self):
        v = FakeVisitSoap(subjective="Fever for 2 days")
        assert "Subjective:" in _format_soap_summary(v)
        assert "Fever for 2 days" in _format_soap_summary(v)

    def test_objective_section_shown(self):
        v = FakeVisitSoap(objective="Temp 38.2°C, BP 120/80")
        assert "Objective:" in _format_soap_summary(v)
        assert "Temp 38.2°C" in _format_soap_summary(v)

    def test_subjective_wins_over_hpi(self):
        """When both subjective and history_present_illness are set, subjective takes priority."""
        v = FakeVisitSoap(
            subjective="S-field content",
            history_present_illness="HPI-field content",
        )
        result = _format_soap_summary(v)
        assert "Subjective:" in result
        assert "S-field content" in result
        assert "History of Present Illness:" not in result
        assert "HPI-field content" not in result

    def test_objective_wins_over_physical_exam(self):
        """When both objective and physical_examination are set, objective takes priority."""
        v = FakeVisitSoap(
            objective="O-field content",
            physical_examination="PE-field content",
        )
        result = _format_soap_summary(v)
        assert "Objective:" in result
        assert "O-field content" in result
        assert "Physical Examination:" not in result
        assert "PE-field content" not in result

    def test_hpi_fallback_when_no_subjective(self):
        """history_present_illness shown when subjective is absent."""
        v = FakeVisitSoap(history_present_illness="HPI content")
        result = _format_soap_summary(v)
        assert "History of Present Illness:" in result
        assert "HPI content" in result

    def test_physical_exam_fallback_when_no_objective(self):
        """physical_examination shown when objective is absent."""
        v = FakeVisitSoap(physical_examination="PE content")
        result = _format_soap_summary(v)
        assert "Physical Examination:" in result
        assert "PE content" in result

    def test_full_soap_with_new_fields(self):
        v = FakeVisitSoap(
            chief_complaint="Chest pain",
            subjective="Pressure-like chest pain radiating to left arm",
            objective="BP 140/90, pulse 92, ECG: ST elevation V1-V4",
            assessment="Acute MI",
            plan="Aspirin 300mg, PCI referral",
        )
        result = _format_soap_summary(v)
        assert "Chief Complaint:" in result
        assert "Subjective:" in result
        assert "Objective:" in result
        assert "Assessment:" in result
        assert "Plan:" in result

    def test_no_fields_returns_default(self):
        v = FakeVisitSoap()
        assert _format_soap_summary(v) == "No SOAP notes recorded."

    def test_sections_double_newline_separated(self):
        v = FakeVisitSoap(subjective="S", objective="O")
        result = _format_soap_summary(v)
        assert "\n\n" in result


# ══════════════════════════════════════════════════════════════════════════════
# 6. API — POST /visits stores new fields
# ══════════════════════════════════════════════════════════════════════════════

class TestCreateVisitPR9:
    def test_visit_type_stored_and_returned(self, dc):
        pid = _create_patient(dc)
        resp = _post_visit(dc, pid, {"visit_type": "OPD"})
        assert resp.status_code == 201
        assert _visit_data(resp)["visit_type"] == "OPD"

    def test_visit_type_ipd(self, dc):
        pid = _create_patient(dc)
        resp = _post_visit(dc, pid, {"visit_type": "IPD"})
        assert _visit_data(resp)["visit_type"] == "IPD"

    def test_visit_type_emergency(self, dc):
        pid = _create_patient(dc)
        resp = _post_visit(dc, pid, {"visit_type": "Emergency"})
        assert _visit_data(resp)["visit_type"] == "Emergency"

    def test_visit_type_followup(self, dc):
        pid = _create_patient(dc)
        resp = _post_visit(dc, pid, {"visit_type": "Follow-up"})
        assert _visit_data(resp)["visit_type"] == "Follow-up"

    def test_visit_type_teleconsult(self, dc):
        pid = _create_patient(dc)
        resp = _post_visit(dc, pid, {"visit_type": "Teleconsult"})
        assert _visit_data(resp)["visit_type"] == "Teleconsult"

    def test_invalid_visit_type_rejected_422(self, dc):
        pid = _create_patient(dc)
        resp = _post_visit(dc, pid, {"visit_type": "WALK_IN"})
        assert resp.status_code == 422

    def test_subjective_stored_and_returned(self, dc):
        pid = _create_patient(dc)
        resp = _post_visit(dc, pid, {"subjective": "Headache and fever for 2 days"})
        assert resp.status_code == 201
        assert _visit_data(resp)["subjective"] == "Headache and fever for 2 days"

    def test_objective_stored_and_returned(self, dc):
        pid = _create_patient(dc)
        resp = _post_visit(dc, pid, {"objective": "Temp 38°C, throat congested"})
        assert resp.status_code == 201
        assert _visit_data(resp)["objective"] == "Temp 38°C, throat congested"

    def test_all_three_new_fields_together(self, dc):
        pid = _create_patient(dc)
        resp = _post_visit(dc, pid, {
            "visit_type": "OPD",
            "subjective": "Patient reports dry cough",
            "objective": "Lungs: bilateral wheeze",
        })
        assert resp.status_code == 201
        data = _visit_data(resp)
        assert data["visit_type"] == "OPD"
        assert data["subjective"] == "Patient reports dry cough"
        assert data["objective"] == "Lungs: bilateral wheeze"

    def test_missing_new_fields_defaults_to_null(self, dc):
        """Backward compat — old clients that don't send new fields get null."""
        pid = _create_patient(dc)
        resp = _post_visit(dc, pid)
        assert resp.status_code == 201
        data = _visit_data(resp)
        assert data["visit_type"] is None
        assert data["subjective"] is None
        assert data["objective"] is None

    def test_new_fields_alongside_full_soap(self, dc):
        pid = _create_patient(dc)
        resp = _post_visit(dc, pid, {
            "visit_type": "Emergency",
            "chief_complaint": "Chest pain",
            "subjective": "Crushing chest pain, 8/10",
            "objective": "BP 90/60, HR 110, diaphoretic",
            "assessment": "Acute MI",
            "plan": "Aspirin, nitroglycerin, PCI",
        })
        assert resp.status_code == 201
        data = _visit_data(resp)
        assert data["visit_type"] == "Emergency"
        assert data["chief_complaint"] == "Chest pain"
        assert data["subjective"] == "Crushing chest pain, 8/10"
        assert data["objective"] == "BP 90/60, HR 110, diaphoretic"
        assert data["assessment"] == "Acute MI"
        assert data["plan"] == "Aspirin, nitroglycerin, PCI"


# ══════════════════════════════════════════════════════════════════════════════
# 7. API — PATCH /visits/{id} updates new fields
# ══════════════════════════════════════════════════════════════════════════════

class TestPatchVisitPR9:
    def test_patch_visit_type(self, dc):
        pid = _create_patient(dc)
        vid = _vid(_post_visit(dc, pid))
        resp = dc.patch(f"/api/v1/visits/{vid}", json={"visit_type": "Follow-up"})
        assert resp.status_code == 200
        assert resp.json()["data"]["visit_type"] == "Follow-up"

    def test_patch_visit_type_invalid_rejected(self, dc):
        pid = _create_patient(dc)
        vid = _vid(_post_visit(dc, pid))
        resp = dc.patch(f"/api/v1/visits/{vid}", json={"visit_type": "INVALID"})
        assert resp.status_code == 422

    def test_patch_subjective(self, dc):
        pid = _create_patient(dc)
        vid = _vid(_post_visit(dc, pid))
        resp = dc.patch(f"/api/v1/visits/{vid}", json={"subjective": "Updated symptoms"})
        assert resp.status_code == 200
        assert resp.json()["data"]["subjective"] == "Updated symptoms"

    def test_patch_objective(self, dc):
        pid = _create_patient(dc)
        vid = _vid(_post_visit(dc, pid))
        resp = dc.patch(f"/api/v1/visits/{vid}", json={"objective": "Updated findings"})
        assert resp.status_code == 200
        assert resp.json()["data"]["objective"] == "Updated findings"

    def test_patch_all_three_new_fields(self, dc):
        pid = _create_patient(dc)
        vid = _vid(_post_visit(dc, pid))
        resp = dc.patch(f"/api/v1/visits/{vid}", json={
            "visit_type": "Teleconsult",
            "subjective": "Video consult — patient reports fatigue",
            "objective": "Visible pallor on camera",
        })
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["visit_type"] == "Teleconsult"
        assert data["subjective"] == "Video consult — patient reports fatigue"
        assert data["objective"] == "Visible pallor on camera"

    def test_patch_subjective_increments_sync_version(self, dc):
        pid = _create_patient(dc)
        resp1 = _post_visit(dc, pid)
        vid = _vid(resp1)
        v1 = _visit_data(resp1)["sync_version"]
        resp2 = dc.patch(f"/api/v1/visits/{vid}", json={"subjective": "Some symptoms"})
        assert resp2.json()["data"]["sync_version"] == v1 + 1

    def test_patch_visit_type_alone_is_valid(self, dc):
        """visit_type alone is a non-empty update — must not return 400."""
        pid = _create_patient(dc)
        vid = _vid(_post_visit(dc, pid))
        resp = dc.patch(f"/api/v1/visits/{vid}", json={"visit_type": "IPD"})
        assert resp.status_code == 200

    def test_patch_overwrite_subjective(self, dc):
        pid = _create_patient(dc)
        vid = _vid(_post_visit(dc, pid, {"subjective": "Initial"}))
        resp = dc.patch(f"/api/v1/visits/{vid}", json={"subjective": "Revised"})
        assert resp.json()["data"]["subjective"] == "Revised"


# ══════════════════════════════════════════════════════════════════════════════
# 8. API — GET /visits/{id}/summary uses subjective/objective
# ══════════════════════════════════════════════════════════════════════════════

class TestVisitSummaryPR9:
    def test_summary_shows_subjective_section(self, dc):
        pid = _create_patient(dc)
        vid = _vid(_post_visit(dc, pid, {"subjective": "Persistent dry cough"}))
        resp = dc.get(f"/api/v1/visits/{vid}/summary")
        assert resp.status_code == 200
        soap = resp.json()["data"]["soap_summary"]
        assert "Subjective:" in soap
        assert "Persistent dry cough" in soap

    def test_summary_shows_objective_section(self, dc):
        pid = _create_patient(dc)
        vid = _vid(_post_visit(dc, pid, {"objective": "Clear breath sounds"}))
        resp = dc.get(f"/api/v1/visits/{vid}/summary")
        soap = resp.json()["data"]["soap_summary"]
        assert "Objective:" in soap
        assert "Clear breath sounds" in soap

    def test_summary_subjective_overrides_hpi(self, dc):
        pid = _create_patient(dc)
        vid = _vid(_post_visit(dc, pid, {
            "subjective": "S-field wins",
            "history_present_illness": "HPI-field loses",
        }))
        soap = dc.get(f"/api/v1/visits/{vid}/summary").json()["data"]["soap_summary"]
        assert "Subjective:" in soap
        assert "S-field wins" in soap
        assert "History of Present Illness:" not in soap

    def test_summary_objective_overrides_physical_exam(self, dc):
        pid = _create_patient(dc)
        vid = _vid(_post_visit(dc, pid, {
            "objective": "O-field wins",
            "physical_examination": "PE-field loses",
        }))
        soap = dc.get(f"/api/v1/visits/{vid}/summary").json()["data"]["soap_summary"]
        assert "Objective:" in soap
        assert "O-field wins" in soap
        assert "Physical Examination:" not in soap

    def test_summary_falls_back_to_hpi_when_no_subjective(self, dc):
        pid = _create_patient(dc)
        vid = _vid(_post_visit(dc, pid, {"history_present_illness": "HPI fallback"}))
        soap = dc.get(f"/api/v1/visits/{vid}/summary").json()["data"]["soap_summary"]
        assert "History of Present Illness:" in soap
        assert "HPI fallback" in soap

    def test_summary_falls_back_to_pe_when_no_objective(self, dc):
        pid = _create_patient(dc)
        vid = _vid(_post_visit(dc, pid, {"physical_examination": "PE fallback"}))
        soap = dc.get(f"/api/v1/visits/{vid}/summary").json()["data"]["soap_summary"]
        assert "Physical Examination:" in soap
        assert "PE fallback" in soap

    def test_summary_full_soap_with_new_fields(self, dc):
        pid = _create_patient(dc)
        vid = _vid(_post_visit(dc, pid, {
            "chief_complaint": "Shortness of breath",
            "subjective": "SOB on exertion, worse at night",
            "objective": "SpO2 92%, bilateral crackles",
            "assessment": "Congestive heart failure",
            "plan": "Furosemide 40mg, restrict fluids",
        }))
        soap = dc.get(f"/api/v1/visits/{vid}/summary").json()["data"]["soap_summary"]
        assert "Chief Complaint:" in soap
        assert "Subjective:" in soap
        assert "Objective:" in soap
        assert "Assessment:" in soap
        assert "Plan:" in soap

    def test_summary_no_new_fields_returns_default(self, dc):
        pid = _create_patient(dc)
        vid = _vid(_post_visit(dc, pid))
        soap = dc.get(f"/api/v1/visits/{vid}/summary").json()["data"]["soap_summary"]
        assert soap == "No SOAP notes recorded."


# ══════════════════════════════════════════════════════════════════════════════
# 9. API — GET /patients/{id}/visits — new fields in history list
# ══════════════════════════════════════════════════════════════════════════════

class TestVisitHistoryPR9:
    def test_visit_type_in_history_list(self, dc):
        pid = _create_patient(dc)
        _post_visit(dc, pid, {"visit_type": "OPD"})
        resp = dc.get(f"/api/v1/patients/{pid}/visits")
        assert resp.status_code == 200
        visit = resp.json()["data"]["visits"][0]
        assert visit["visit_type"] == "OPD"

    def test_subjective_in_history_list(self, dc):
        pid = _create_patient(dc)
        _post_visit(dc, pid, {"subjective": "Visible in history"})
        resp = dc.get(f"/api/v1/patients/{pid}/visits")
        visit = resp.json()["data"]["visits"][0]
        assert visit["subjective"] == "Visible in history"

    def test_objective_in_history_list(self, dc):
        pid = _create_patient(dc)
        _post_visit(dc, pid, {"objective": "Objective in history"})
        resp = dc.get(f"/api/v1/patients/{pid}/visits")
        visit = resp.json()["data"]["visits"][0]
        assert visit["objective"] == "Objective in history"

    def test_null_new_fields_in_history_for_old_visits(self, dc):
        pid = _create_patient(dc)
        _post_visit(dc, pid)
        resp = dc.get(f"/api/v1/patients/{pid}/visits")
        visit = resp.json()["data"]["visits"][0]
        assert visit["visit_type"] is None
        assert visit["subjective"] is None
        assert visit["objective"] is None

    def test_multiple_visits_different_types(self, dc):
        pid = _create_patient(dc)
        _post_visit(dc, pid, {"visit_type": "OPD", "visit_date": "2026-03-01T10:00:00Z"})
        _post_visit(dc, pid, {"visit_type": "Follow-up", "visit_date": "2026-03-02T10:00:00Z"})
        resp = dc.get(f"/api/v1/patients/{pid}/visits")
        types = [v["visit_type"] for v in resp.json()["data"]["visits"]]
        assert "OPD" in types
        assert "Follow-up" in types
