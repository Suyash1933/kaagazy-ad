"""Tests for new/updated schemas introduced in PRs 2, 3, 5, 6, and 8.

Covers:
  PR-2: VitalsInlineCreate (field bounds), VisitWithVitalsCreate, VisitWithVitalsResponse
  PR-3: SoapPatchUpdate (sync_version, excluded structural fields)
  PR-5: VisitHistoryMeta, VisitHistoryResponse
  PR-6: VisitSummaryResponse
  PR-8: VisitResponse sync fields (backward-compatible Nones)
"""

from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.modules.visit.schemas import (
    HeightUnit,
    SoapPatchUpdate,
    TemperatureUnit,
    VisitHistoryMeta,
    VisitHistoryResponse,
    VisitResponse,
    VisitStatus,
    VisitSummaryResponse,
    VisitWithVitalsCreate,
    VisitWithVitalsResponse,
    VitalsInlineCreate,
    VitalsResponse,
    WeightUnit,
)


# ═════════════════════════════════════════════════════════════════════════════
# VitalsInlineCreate — PR-2
# ═════════════════════════════════════════════════════════════════════════════


class TestVitalsInlineCreate:
    # ── visit_id must be absent ─────────────────────────────────────────────

    def test_no_visit_id_field(self):
        """VitalsInlineCreate omits visit_id — server assigns it atomically."""
        v = VitalsInlineCreate()
        assert not hasattr(v, "visit_id")

    # ── BP systolic ─────────────────────────────────────────────────────────

    def test_bp_systolic_valid_zero(self):
        assert VitalsInlineCreate(blood_pressure_systolic=0).blood_pressure_systolic == 0

    def test_bp_systolic_valid_boundary_400(self):
        assert VitalsInlineCreate(blood_pressure_systolic=400).blood_pressure_systolic == 400

    def test_bp_systolic_above_400_rejected(self):
        with pytest.raises(ValidationError):
            VitalsInlineCreate(blood_pressure_systolic=401)

    def test_bp_systolic_negative_rejected(self):
        with pytest.raises(ValidationError):
            VitalsInlineCreate(blood_pressure_systolic=-1)

    # ── BP diastolic ────────────────────────────────────────────────────────

    def test_bp_diastolic_valid_boundary(self):
        assert VitalsInlineCreate(blood_pressure_diastolic=400).blood_pressure_diastolic == 400

    def test_bp_diastolic_above_400_rejected(self):
        with pytest.raises(ValidationError):
            VitalsInlineCreate(blood_pressure_diastolic=401)

    # ── Heart rate ──────────────────────────────────────────────────────────

    def test_heart_rate_valid_zero(self):
        assert VitalsInlineCreate(heart_rate=0).heart_rate == 0

    def test_heart_rate_valid_boundary_300(self):
        assert VitalsInlineCreate(heart_rate=300).heart_rate == 300

    def test_heart_rate_above_300_rejected(self):
        with pytest.raises(ValidationError):
            VitalsInlineCreate(heart_rate=301)

    def test_heart_rate_negative_rejected(self):
        with pytest.raises(ValidationError):
            VitalsInlineCreate(heart_rate=-1)

    # ── Respiratory rate ────────────────────────────────────────────────────

    def test_respiratory_rate_boundary_100(self):
        assert VitalsInlineCreate(respiratory_rate=100).respiratory_rate == 100

    def test_respiratory_rate_above_100_rejected(self):
        with pytest.raises(ValidationError):
            VitalsInlineCreate(respiratory_rate=101)

    # ── Oxygen saturation ───────────────────────────────────────────────────

    def test_spo2_valid_range(self):
        assert VitalsInlineCreate(oxygen_saturation=98).oxygen_saturation == 98

    def test_spo2_boundary_0(self):
        assert VitalsInlineCreate(oxygen_saturation=0).oxygen_saturation == 0

    def test_spo2_boundary_100(self):
        assert VitalsInlineCreate(oxygen_saturation=100).oxygen_saturation == 100

    def test_spo2_above_100_rejected(self):
        with pytest.raises(ValidationError):
            VitalsInlineCreate(oxygen_saturation=101)

    def test_spo2_negative_rejected(self):
        with pytest.raises(ValidationError):
            VitalsInlineCreate(oxygen_saturation=-1)

    # ── Fully empty and fully populated ─────────────────────────────────────

    def test_empty_is_valid(self):
        v = VitalsInlineCreate()
        assert v.blood_pressure_systolic is None
        assert v.heart_rate is None
        assert v.oxygen_saturation is None

    def test_fully_populated(self):
        v = VitalsInlineCreate(
            blood_pressure_systolic=120,
            blood_pressure_diastolic=80,
            heart_rate=72,
            respiratory_rate=16,
            temperature=Decimal("37.0"),
            temperature_unit=TemperatureUnit.CELSIUS,
            oxygen_saturation=98,
            weight=Decimal("70.0"),
            weight_unit=WeightUnit.KG,
            height=Decimal("175.0"),
            height_unit=HeightUnit.CM,
            notes="All within normal range",
        )
        assert v.heart_rate == 72
        assert v.height_unit == HeightUnit.CM
        assert v.notes == "All within normal range"

    def test_invalid_temperature_unit_rejected(self):
        with pytest.raises(ValidationError):
            VitalsInlineCreate(temperature=Decimal("37.0"), temperature_unit="Kelvin")

    def test_invalid_weight_unit_rejected(self):
        with pytest.raises(ValidationError):
            VitalsInlineCreate(weight=Decimal("70.0"), weight_unit="stones")

    def test_invalid_height_unit_rejected(self):
        with pytest.raises(ValidationError):
            VitalsInlineCreate(height=Decimal("175.0"), height_unit="feet")


# ═════════════════════════════════════════════════════════════════════════════
# VisitWithVitalsCreate — PR-2
# ═════════════════════════════════════════════════════════════════════════════


class TestVisitWithVitalsCreate:
    def test_minimal_required_fields(self):
        v = VisitWithVitalsCreate(
            patient_id=uuid4(),
            doctor_id=uuid4(),
            visit_date=datetime(2026, 2, 14, 10, 30),
        )
        assert v.vitals is None
        assert v.ai_generated is False
        assert v.chief_complaint is None

    def test_missing_patient_id_raises(self):
        with pytest.raises(ValidationError):
            VisitWithVitalsCreate(doctor_id=uuid4(), visit_date=datetime(2026, 2, 14))

    def test_missing_doctor_id_raises(self):
        with pytest.raises(ValidationError):
            VisitWithVitalsCreate(patient_id=uuid4(), visit_date=datetime(2026, 2, 14))

    def test_missing_visit_date_raises(self):
        with pytest.raises(ValidationError):
            VisitWithVitalsCreate(patient_id=uuid4(), doctor_id=uuid4())

    def test_with_inline_vitals(self):
        v = VisitWithVitalsCreate(
            patient_id=uuid4(),
            doctor_id=uuid4(),
            visit_date=datetime(2026, 2, 14, 10, 30),
            vitals=VitalsInlineCreate(heart_rate=72, oxygen_saturation=98),
        )
        assert v.vitals is not None
        assert v.vitals.heart_rate == 72

    def test_all_soap_fields(self):
        v = VisitWithVitalsCreate(
            patient_id=uuid4(),
            doctor_id=uuid4(),
            visit_date=datetime(2026, 2, 14),
            chief_complaint="Cough",
            history_present_illness="2 weeks",
            physical_examination="Clear lungs",
            assessment="Bronchitis",
            plan="Rest and fluids",
            note_soap="S:Cough. O:Clear. A:Bronchitis. P:Rest.",
            follow_up_date=date(2026, 3, 1),
            ai_generated=True,
        )
        assert v.chief_complaint == "Cough"
        assert v.ai_generated is True
        assert v.follow_up_date == date(2026, 3, 1)

    def test_no_status_field(self):
        """Status is intentionally excluded — server always forces Draft."""
        v = VisitWithVitalsCreate(
            patient_id=uuid4(), doctor_id=uuid4(), visit_date=datetime(2026, 1, 1)
        )
        assert not hasattr(v, "status")

    def test_invalid_patient_id_rejected(self):
        with pytest.raises(ValidationError):
            VisitWithVitalsCreate(
                patient_id="not-a-uuid",
                doctor_id=uuid4(),
                visit_date=datetime(2026, 1, 1),
            )


# ═════════════════════════════════════════════════════════════════════════════
# VisitWithVitalsResponse — PR-2
# ═════════════════════════════════════════════════════════════════════════════


class TestVisitWithVitalsResponse:
    def _make_visit_response(self):
        now = datetime.now()
        return VisitResponse(
            visit_id=uuid4(),
            patient_id=uuid4(),
            doctor_id=uuid4(),
            visit_date=now,
            status=VisitStatus.DRAFT,
            created_at=now,
            updated_at=now,
        )

    def test_visit_only(self):
        r = VisitWithVitalsResponse(visit=self._make_visit_response(), vitals=None)
        assert r.vitals is None

    def test_visit_with_vitals(self):
        now = datetime.now()
        vitals = VitalsResponse(
            vital_id=uuid4(),
            visit_id=uuid4(),
            heart_rate=72,
            recorded_at=now,
        )
        r = VisitWithVitalsResponse(visit=self._make_visit_response(), vitals=vitals)
        assert r.vitals is not None
        assert r.vitals.heart_rate == 72

    def test_missing_visit_raises(self):
        with pytest.raises(ValidationError):
            VisitWithVitalsResponse(vitals=None)


# ═════════════════════════════════════════════════════════════════════════════
# SoapPatchUpdate — PR-3 + PR-A3
# ═════════════════════════════════════════════════════════════════════════════


class TestSoapPatchUpdate:
    def test_empty_is_valid(self):
        s = SoapPatchUpdate()
        assert s.sync_version is None
        assert s.chief_complaint is None

    def test_sync_version_optional(self):
        s = SoapPatchUpdate(sync_version=5)
        assert s.sync_version == 5

    def test_sync_version_defaults_to_none(self):
        s = SoapPatchUpdate(chief_complaint="Fever")
        assert s.sync_version is None

    def test_all_soap_narrative_fields(self):
        s = SoapPatchUpdate(
            chief_complaint="Headache",
            history_present_illness="3-day history",
            physical_examination="Normal neuro exam",
            assessment="Tension headache",
            plan="NSAIDs PRN",
            note_soap="S:HA. O:Normal. A:THA. P:NSAIDs.",
        )
        assert s.plan == "NSAIDs PRN"
        assert s.note_soap is not None

    def test_follow_up_date_and_ai_generated(self):
        s = SoapPatchUpdate(follow_up_date=date(2026, 4, 1), ai_generated=True)
        assert s.follow_up_date == date(2026, 4, 1)
        assert s.ai_generated is True

    def test_no_patient_id_field(self):
        """Structural fields excluded — cannot reassign patient after creation."""
        s = SoapPatchUpdate()
        assert not hasattr(s, "patient_id")

    def test_no_doctor_id_field(self):
        s = SoapPatchUpdate()
        assert not hasattr(s, "doctor_id")

    def test_no_status_field(self):
        """Status transitions are excluded — use /finalize instead."""
        s = SoapPatchUpdate()
        assert not hasattr(s, "status")

    def test_model_dump_can_exclude_sync_version(self):
        """Callers exclude sync_version before passing updates to the DB layer."""
        s = SoapPatchUpdate(chief_complaint="Cough", sync_version=2)
        dumped = s.model_dump(exclude={"sync_version"})
        assert "sync_version" not in dumped
        assert dumped.get("chief_complaint") == "Cough"

    def test_model_dump_only_none_values(self):
        s = SoapPatchUpdate()
        dumped = s.model_dump(exclude={"sync_version"})
        assert all(v is None for v in dumped.values())


# ═════════════════════════════════════════════════════════════════════════════
# VisitResponse — PR-8 offline sync fields
# ═════════════════════════════════════════════════════════════════════════════


class TestVisitResponseSyncFields:
    def _make_response(self, **extra):
        now = datetime.now()
        return VisitResponse(
            visit_id=uuid4(),
            patient_id=uuid4(),
            doctor_id=uuid4(),
            visit_date=now,
            status=VisitStatus.DRAFT,
            created_at=now,
            updated_at=now,
            **extra,
        )

    def test_sync_fields_default_to_none(self):
        r = self._make_response()
        assert r.sync_version is None
        assert r.sync_status is None
        assert r.device_id is None
        assert r.last_synced_at is None

    def test_sync_version_populated(self):
        r = self._make_response(sync_version=1)
        assert r.sync_version == 1

    def test_sync_version_incremented(self):
        r = self._make_response(sync_version=5)
        assert r.sync_version == 5

    def test_sync_status_populated(self):
        r = self._make_response(sync_status="synced")
        assert r.sync_status == "synced"

    def test_sync_status_pending(self):
        r = self._make_response(sync_status="pending")
        assert r.sync_status == "pending"

    def test_device_id_populated(self):
        did = uuid4()
        r = self._make_response(device_id=did)
        assert r.device_id == did

    def test_last_synced_at_populated(self):
        now = datetime.now()
        r = self._make_response(last_synced_at=now)
        assert r.last_synced_at == now

    def test_backward_compat_missing_sync_fields_ok(self):
        """Old visits without sync fields deserialise without error."""
        now = datetime.now()
        # Simulate row from DB that has no sync columns (all None)
        r = VisitResponse(
            visit_id=uuid4(),
            patient_id=uuid4(),
            doctor_id=uuid4(),
            visit_date=now,
            status=VisitStatus.FINALIZED,
            created_at=now,
            updated_at=now,
            finalized_at=now,
            finalized_by=uuid4(),
        )
        assert r.sync_version is None
        assert r.sync_status is None


# ═════════════════════════════════════════════════════════════════════════════
# VisitHistoryMeta + VisitHistoryResponse — PR-5
# ═════════════════════════════════════════════════════════════════════════════


class TestVisitHistorySchemas:
    def test_meta_all_fields(self):
        m = VisitHistoryMeta(total=150, page=3, page_size=20)
        assert m.total == 150
        assert m.page == 3
        assert m.page_size == 20

    def test_meta_first_page(self):
        m = VisitHistoryMeta(total=0, page=1, page_size=20)
        assert m.total == 0

    def test_response_empty_list(self):
        r = VisitHistoryResponse(
            visits=[],
            meta=VisitHistoryMeta(total=0, page=1, page_size=20),
        )
        assert r.visits == []
        assert r.meta.total == 0

    def test_response_single_visit(self):
        now = datetime.now()
        vr = VisitResponse(
            visit_id=uuid4(),
            patient_id=uuid4(),
            doctor_id=uuid4(),
            visit_date=now,
            status=VisitStatus.DRAFT,
            created_at=now,
            updated_at=now,
        )
        r = VisitHistoryResponse(
            visits=[vr],
            meta=VisitHistoryMeta(total=1, page=1, page_size=20),
        )
        assert len(r.visits) == 1

    def test_response_multiple_visits(self):
        now = datetime.now()
        visits = [
            VisitResponse(
                visit_id=uuid4(),
                patient_id=uuid4(),
                doctor_id=uuid4(),
                visit_date=now,
                status=VisitStatus.DRAFT,
                created_at=now,
                updated_at=now,
            )
            for _ in range(5)
        ]
        r = VisitHistoryResponse(
            visits=visits,
            meta=VisitHistoryMeta(total=20, page=1, page_size=5),
        )
        assert len(r.visits) == 5
        assert r.meta.total == 20

    def test_missing_visits_field_raises(self):
        with pytest.raises(ValidationError):
            VisitHistoryResponse(meta=VisitHistoryMeta(total=0, page=1, page_size=20))

    def test_missing_meta_field_raises(self):
        with pytest.raises(ValidationError):
            VisitHistoryResponse(visits=[])


# ═════════════════════════════════════════════════════════════════════════════
# VisitSummaryResponse — PR-6
# ═════════════════════════════════════════════════════════════════════════════


class TestVisitSummaryResponse:
    def test_required_fields_only(self):
        now = datetime.now()
        r = VisitSummaryResponse(
            visit_id=uuid4(),
            patient_id=uuid4(),
            visit_date=now,
            status=VisitStatus.FINALIZED,
            soap_summary="Chief Complaint:\nFever",
        )
        assert r.vitals_summary is None

    def test_with_vitals_summary(self):
        now = datetime.now()
        r = VisitSummaryResponse(
            visit_id=uuid4(),
            patient_id=uuid4(),
            visit_date=now,
            status=VisitStatus.DRAFT,
            soap_summary="No SOAP notes recorded.",
            vitals_summary="BP: 120/80 mmHg | HR: 72 bpm",
        )
        assert r.vitals_summary == "BP: 120/80 mmHg | HR: 72 bpm"

    def test_missing_visit_id_raises(self):
        with pytest.raises(ValidationError):
            VisitSummaryResponse(
                patient_id=uuid4(),
                visit_date=datetime.now(),
                status=VisitStatus.DRAFT,
                soap_summary="...",
            )

    def test_missing_soap_summary_raises(self):
        with pytest.raises(ValidationError):
            VisitSummaryResponse(
                visit_id=uuid4(),
                patient_id=uuid4(),
                visit_date=datetime.now(),
                status=VisitStatus.DRAFT,
            )

    def test_status_values(self):
        now = datetime.now()
        for status in VisitStatus:
            r = VisitSummaryResponse(
                visit_id=uuid4(),
                patient_id=uuid4(),
                visit_date=now,
                status=status,
                soap_summary="...",
            )
            assert r.status == status

    def test_default_message_soap_summary(self):
        now = datetime.now()
        r = VisitSummaryResponse(
            visit_id=uuid4(),
            patient_id=uuid4(),
            visit_date=now,
            status=VisitStatus.DRAFT,
            soap_summary="No SOAP notes recorded.",
        )
        assert r.soap_summary == "No SOAP notes recorded."

    def test_multi_line_soap_summary(self):
        now = datetime.now()
        soap = "Chief Complaint:\nFever\n\nAssessment:\nViral infection"
        r = VisitSummaryResponse(
            visit_id=uuid4(),
            patient_id=uuid4(),
            visit_date=now,
            status=VisitStatus.FINALIZED,
            soap_summary=soap,
        )
        assert "\n" in r.soap_summary
