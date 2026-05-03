"""Unit tests for internal service helpers (no DB needed).

Tests _calculate_bmi, _build_change_log, _format_soap_summary,
and _format_vitals_summary from app/modules/visit/service.py.
"""

from decimal import Decimal

import pytest

from app.modules.visit.schemas import HeightUnit, TemperatureUnit, VisitStatus, WeightUnit
from app.modules.visit.service import (
    _build_change_log,
    _calculate_bmi,
    _format_soap_summary,
    _format_vitals_summary,
)


# ─── Minimal stand-ins for ORM objects ────────────────────────────────────────


class FakeVisit:
    """Attribute bag used in place of a real SQLAlchemy Visit instance."""

    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)
        # Provide None for every SOAP field not explicitly supplied
        for field in (
            "chief_complaint",
            "subjective",              # PR-9: S in SOAP
            "objective",               # PR-9: O in SOAP
            "history_present_illness",
            "physical_examination",
            "assessment",
            "plan",
            "note_soap",
        ):
            if not hasattr(self, field):
                setattr(self, field, None)


class FakeVitals:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)


# ═════════════════════════════════════════════════════════════════════════════
# _calculate_bmi
# ═════════════════════════════════════════════════════════════════════════════


class TestCalculateBmi:
    def test_kg_and_cm_typical(self):
        # 70 kg / (1.70 m)² = 24.2
        bmi = _calculate_bmi(Decimal("70"), WeightUnit.KG, Decimal("170"), HeightUnit.CM)
        assert bmi == Decimal("24.2")

    def test_kg_and_cm_normal_weight(self):
        # 65 kg / (1.75 m)² ≈ 21.2
        bmi = _calculate_bmi(Decimal("65"), WeightUnit.KG, Decimal("175"), HeightUnit.CM)
        assert bmi is not None
        assert 20.0 < float(bmi) < 22.0

    def test_lbs_and_inches_typical(self):
        # 154 lbs = ~69.85 kg, 67 in = ~1.70 m → BMI ≈ 24.2
        bmi = _calculate_bmi(Decimal("154"), WeightUnit.LBS, Decimal("67"), HeightUnit.INCHES)
        assert bmi is not None
        assert 22.0 < float(bmi) < 26.0

    def test_lbs_and_inches_obese(self):
        # 250 lbs ≈ 113.4 kg, 66 in ≈ 1.676 m → BMI ≈ 40.4
        bmi = _calculate_bmi(Decimal("250"), WeightUnit.LBS, Decimal("66"), HeightUnit.INCHES)
        assert bmi is not None
        assert float(bmi) > 40.0

    def test_none_weight_returns_none(self):
        assert _calculate_bmi(None, WeightUnit.KG, Decimal("170"), HeightUnit.CM) is None

    def test_none_height_returns_none(self):
        assert _calculate_bmi(Decimal("70"), WeightUnit.KG, None, HeightUnit.CM) is None

    def test_zero_height_returns_none(self):
        assert _calculate_bmi(Decimal("70"), WeightUnit.KG, Decimal("0"), HeightUnit.CM) is None

    def test_both_none_returns_none(self):
        assert _calculate_bmi(None, None, None, None) is None

    def test_none_weight_unit_defaults_to_kg_path(self):
        # No weight unit: the service treats None as kg
        bmi = _calculate_bmi(Decimal("70"), None, Decimal("170"), HeightUnit.CM)
        assert bmi is not None

    def test_none_height_unit_defaults_to_cm_path(self):
        bmi = _calculate_bmi(Decimal("70"), WeightUnit.KG, Decimal("170"), None)
        assert bmi is not None

    def test_returns_decimal_type(self):
        bmi = _calculate_bmi(Decimal("70"), WeightUnit.KG, Decimal("175"), HeightUnit.CM)
        assert isinstance(bmi, Decimal)

    def test_result_rounded_to_one_decimal_place(self):
        bmi = _calculate_bmi(Decimal("70"), WeightUnit.KG, Decimal("175"), HeightUnit.CM)
        # 70 / 3.0625 = 22.857... → rounds to 22.9
        assert bmi == Decimal("22.9")

    def test_underweight_bmi(self):
        # 45 kg, 175 cm → 14.7
        bmi = _calculate_bmi(Decimal("45"), WeightUnit.KG, Decimal("175"), HeightUnit.CM)
        assert float(bmi) < 18.5

    def test_obese_bmi(self):
        # 120 kg, 170 cm → 41.5
        bmi = _calculate_bmi(Decimal("120"), WeightUnit.KG, Decimal("170"), HeightUnit.CM)
        assert float(bmi) > 40.0

    def test_extreme_tall_height(self):
        # 70 kg, 220 cm (very tall) → very low BMI
        bmi = _calculate_bmi(Decimal("70"), WeightUnit.KG, Decimal("220"), HeightUnit.CM)
        assert bmi is not None
        assert float(bmi) < 20.0

    def test_very_small_weight_lbs(self):
        # 50 lbs ≈ 22.7 kg, 60 inches = 1.524 m → BMI ≈ 9.8
        bmi = _calculate_bmi(Decimal("50"), WeightUnit.LBS, Decimal("60"), HeightUnit.INCHES)
        assert bmi is not None
        assert float(bmi) < 15.0


# ═════════════════════════════════════════════════════════════════════════════
# _build_change_log
# ═════════════════════════════════════════════════════════════════════════════


class TestBuildChangeLog:
    # ── PHI fields → "modified" ────────────────────────────────────────────

    def test_chief_complaint_is_masked(self):
        visit = FakeVisit(chief_complaint="Old complaint")
        log = _build_change_log(visit, {"chief_complaint": "New complaint"})
        assert log["chief_complaint"] == "modified"

    def test_hpi_is_masked(self):
        visit = FakeVisit(history_present_illness="Old HPI")
        log = _build_change_log(visit, {"history_present_illness": "New HPI"})
        assert log["history_present_illness"] == "modified"

    def test_physical_examination_is_masked(self):
        visit = FakeVisit(physical_examination="Old PE")
        log = _build_change_log(visit, {"physical_examination": "New PE"})
        assert log["physical_examination"] == "modified"

    def test_assessment_is_masked(self):
        visit = FakeVisit(assessment="Old")
        log = _build_change_log(visit, {"assessment": "New"})
        assert log["assessment"] == "modified"

    def test_plan_is_masked(self):
        visit = FakeVisit(plan="Old plan")
        log = _build_change_log(visit, {"plan": "New plan"})
        assert log["plan"] == "modified"

    def test_note_soap_is_masked(self):
        visit = FakeVisit(note_soap="Old SOAP")
        log = _build_change_log(visit, {"note_soap": "New SOAP"})
        assert log["note_soap"] == "modified"

    def test_notes_is_masked(self):
        visit = FakeVisit()
        log = _build_change_log(visit, {"notes": "Patient notes"})
        assert log["notes"] == "modified"

    def test_all_seven_phi_fields_masked(self):
        phi = [
            "chief_complaint",
            "history_present_illness",
            "physical_examination",
            "assessment",
            "plan",
            "note_soap",
            "notes",
        ]
        updates = {f: "any text" for f in phi}
        visit = FakeVisit(**{f: "old" for f in phi})
        log = _build_change_log(visit, updates)
        for field in phi:
            assert log[field] == "modified", f"{field} was not masked to 'modified'"

    # ── Non-PHI fields → {from, to} ────────────────────────────────────────

    def test_follow_up_date_stores_from_to(self):
        visit = FakeVisit(follow_up_date="2026-02-01")
        log = _build_change_log(visit, {"follow_up_date": "2026-03-01"})
        assert log["follow_up_date"] == {"from": "2026-02-01", "to": "2026-03-01"}

    def test_ai_generated_stores_from_to(self):
        visit = FakeVisit(ai_generated=False)
        log = _build_change_log(visit, {"ai_generated": True})
        assert log["ai_generated"] == {"from": "False", "to": "True"}

    def test_non_phi_none_old_value(self):
        visit = FakeVisit(follow_up_date=None)
        log = _build_change_log(visit, {"follow_up_date": "2026-03-01"})
        assert log["follow_up_date"]["from"] is None
        assert log["follow_up_date"]["to"] == "2026-03-01"

    def test_non_phi_none_new_value(self):
        visit = FakeVisit(follow_up_date="2026-02-01")
        log = _build_change_log(visit, {"follow_up_date": None})
        assert log["follow_up_date"]["from"] == "2026-02-01"
        assert log["follow_up_date"]["to"] is None

    def test_both_old_and_new_none(self):
        visit = FakeVisit(follow_up_date=None)
        log = _build_change_log(visit, {"follow_up_date": None})
        assert log["follow_up_date"] == {"from": None, "to": None}

    # ── Mixed and edge cases ───────────────────────────────────────────────

    def test_mixed_phi_and_non_phi(self):
        visit = FakeVisit(chief_complaint="cough", follow_up_date=None, ai_generated=True)
        log = _build_change_log(
            visit,
            {"chief_complaint": "fever", "follow_up_date": "2026-04-01", "ai_generated": False},
        )
        assert log["chief_complaint"] == "modified"
        assert log["follow_up_date"]["from"] is None
        assert log["ai_generated"]["from"] == "True"

    def test_empty_updates_returns_empty_dict(self):
        visit = FakeVisit(chief_complaint="anything")
        assert _build_change_log(visit, {}) == {}

    def test_unknown_field_treated_as_non_phi(self):
        visit = FakeVisit(sync_version=1)
        log = _build_change_log(visit, {"sync_version": 2})
        assert log["sync_version"] == {"from": "1", "to": "2"}

    def test_phi_new_value_not_stored_verbatim(self):
        """The actual content of PHI fields must never appear in the log."""
        visit = FakeVisit(chief_complaint="sensitive medical info")
        log = _build_change_log(visit, {"chief_complaint": "other sensitive info"})
        assert "sensitive" not in str(log)
        assert log["chief_complaint"] == "modified"


# ═════════════════════════════════════════════════════════════════════════════
# _format_soap_summary
# ═════════════════════════════════════════════════════════════════════════════


class TestFormatSoapSummary:
    def test_empty_visit_returns_default_message(self):
        visit = FakeVisit()
        assert _format_soap_summary(visit) == "No SOAP notes recorded."

    def test_all_none_fields_returns_default(self):
        visit = FakeVisit(
            chief_complaint=None,
            history_present_illness=None,
            physical_examination=None,
            assessment=None,
            plan=None,
        )
        assert _format_soap_summary(visit) == "No SOAP notes recorded."

    def test_chief_complaint_only(self):
        visit = FakeVisit(chief_complaint="Fever for 3 days")
        result = _format_soap_summary(visit)
        assert "Chief Complaint:" in result
        assert "Fever for 3 days" in result
        assert "Assessment:" not in result
        assert "Plan:" not in result

    def test_all_five_fields_present(self):
        visit = FakeVisit(
            chief_complaint="Cough",
            history_present_illness="2-week dry cough",
            physical_examination="Lungs clear bilaterally",
            assessment="Acute bronchitis",
            plan="Rest, fluids, follow up 1 week",
        )
        result = _format_soap_summary(visit)
        assert "Chief Complaint:" in result
        assert "History of Present Illness:" in result
        assert "Physical Examination:" in result
        assert "Assessment:" in result
        assert "Plan:" in result

    def test_assessment_and_plan_only(self):
        visit = FakeVisit(assessment="Type 2 Diabetes", plan="Metformin 500mg BD")
        result = _format_soap_summary(visit)
        assert "Assessment:" in result
        assert "Plan:" in result
        assert "Chief Complaint:" not in result
        assert "History of Present Illness:" not in result

    def test_sections_separated_by_double_newline(self):
        visit = FakeVisit(chief_complaint="A", assessment="B")
        result = _format_soap_summary(visit)
        assert "\n\n" in result

    def test_content_appears_after_section_header(self):
        visit = FakeVisit(chief_complaint="Headache", assessment="Tension headache")
        result = _format_soap_summary(visit)
        cc_idx = result.index("Chief Complaint:")
        asses_idx = result.index("Assessment:")
        assert cc_idx < asses_idx

    def test_returns_string_type(self):
        visit = FakeVisit()
        assert isinstance(_format_soap_summary(visit), str)

    def test_empty_string_fields_treated_as_absent(self):
        """Empty strings are falsy → treated the same as None."""
        visit = FakeVisit(chief_complaint="", assessment="")
        assert _format_soap_summary(visit) == "No SOAP notes recorded."


# ═════════════════════════════════════════════════════════════════════════════
# _format_vitals_summary
# ═════════════════════════════════════════════════════════════════════════════


class TestFormatVitalsSummary:
    def _empty_vitals(self):
        return FakeVitals(
            blood_pressure_systolic=None,
            blood_pressure_diastolic=None,
            heart_rate=None,
            respiratory_rate=None,
            temperature=None,
            temperature_unit=None,
            oxygen_saturation=None,
            bmi=None,
        )

    def test_none_vitals_returns_none(self):
        assert _format_vitals_summary(None) is None

    def test_all_none_fields_returns_none(self):
        assert _format_vitals_summary(self._empty_vitals()) is None

    def test_blood_pressure_included(self):
        v = self._empty_vitals()
        v.blood_pressure_systolic = 120
        v.blood_pressure_diastolic = 80
        result = _format_vitals_summary(v)
        assert result is not None
        assert "BP: 120/80 mmHg" in result

    def test_heart_rate_included(self):
        v = self._empty_vitals()
        v.heart_rate = 72
        result = _format_vitals_summary(v)
        assert "HR: 72 bpm" in result

    def test_respiratory_rate_included(self):
        v = self._empty_vitals()
        v.respiratory_rate = 16
        result = _format_vitals_summary(v)
        assert "RR: 16 /min" in result

    def test_temperature_celsius_included(self):
        v = self._empty_vitals()
        v.temperature = Decimal("37.0")
        v.temperature_unit = TemperatureUnit.CELSIUS
        result = _format_vitals_summary(v)
        assert "37.0" in result
        assert "Celsius" in result

    def test_temperature_fahrenheit_included(self):
        v = self._empty_vitals()
        v.temperature = Decimal("98.6")
        v.temperature_unit = TemperatureUnit.FAHRENHEIT
        result = _format_vitals_summary(v)
        assert "98.6" in result
        assert "Fahrenheit" in result

    def test_oxygen_saturation_included(self):
        v = self._empty_vitals()
        v.oxygen_saturation = 98
        result = _format_vitals_summary(v)
        assert "SpO2: 98%" in result

    def test_bmi_included(self):
        v = self._empty_vitals()
        v.bmi = Decimal("25.0")
        result = _format_vitals_summary(v)
        assert "BMI: 25.0" in result

    def test_all_fields_pipe_separated(self):
        v = FakeVitals(
            blood_pressure_systolic=120,
            blood_pressure_diastolic=80,
            heart_rate=72,
            respiratory_rate=16,
            temperature=Decimal("37.0"),
            temperature_unit=TemperatureUnit.CELSIUS,
            oxygen_saturation=98,
            bmi=Decimal("22.5"),
        )
        result = _format_vitals_summary(v)
        assert result is not None
        pipes = result.count("|")
        assert pipes >= 3  # at least 4 sections = 3 pipes

    def test_partial_bp_missing_diastolic_not_shown(self):
        """If only systolic is set (diastolic=None), BP section is skipped."""
        v = self._empty_vitals()
        v.blood_pressure_systolic = 120
        # diastolic = None
        result = _format_vitals_summary(v)
        # Either None or doesn't include "BP:"
        if result is not None:
            assert "BP:" not in result

    def test_returns_string_when_any_field_present(self):
        v = self._empty_vitals()
        v.heart_rate = 80
        assert isinstance(_format_vitals_summary(v), str)
