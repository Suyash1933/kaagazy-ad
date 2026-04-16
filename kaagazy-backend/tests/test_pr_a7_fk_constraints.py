"""Tests for PR-A7: FK constraint behavior.

Verifies:
  - ON DELETE RESTRICT: cannot delete a patient who has visits.
  - ON DELETE CASCADE:  deleting a visit automatically deletes its vitals.
  - Safe operations (no visits, no vitals) succeed without errors.
  - Multiple visits/vitals are handled independently.

NOTE: All DELETE operations use raw SQL (sqlalchemy.text) instead of ORM
session.delete().  The ORM intercepts before DB constraints can fire — it
tries to SET NULL on child FK columns, which fails on NOT-NULL columns.
Raw SQL bypasses ORM cascade and lets PostgreSQL enforce RESTRICT/CASCADE
directly.
"""

from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.modules.visit.models import Visit, Vitals
from app.modules.visit.schemas import VisitStatus
from tests.conftest import MOCK_USER_ID, TestingSessionLocal, _create_patient


# ─── Seed helpers ─────────────────────────────────────────────────────────────


def _seed_visit(patient_id: UUID, db) -> Visit:
    """Insert a minimal Visit row into db (does NOT commit)."""
    visit = Visit(
        patient_id=patient_id,
        doctor_id=MOCK_USER_ID,
        visit_date=datetime(2026, 2, 14, 10, 30, tzinfo=timezone.utc),
        status=VisitStatus.DRAFT,
        sync_version=1,
    )
    db.add(visit)
    db.flush()
    return visit


def _seed_vitals(visit_id: UUID, db) -> Vitals:
    """Insert a minimal Vitals row into db (does NOT commit)."""
    vitals = Vitals(visit_id=visit_id, recorded_by=MOCK_USER_ID)
    db.add(vitals)
    db.flush()
    return vitals


def _raw_delete_patient(sess, patient_id: UUID):
    """DELETE patient via raw SQL — bypasses ORM cascade, triggers DB-level constraints."""
    sess.execute(
        text("DELETE FROM patients WHERE patient_id = :pid"),
        {"pid": str(patient_id)},
    )


def _raw_delete_visit(sess, visit_id: UUID):
    """DELETE visit via raw SQL — bypasses ORM cascade, triggers DB-level CASCADE on vitals."""
    sess.execute(
        text("DELETE FROM visits WHERE visit_id = :vid"),
        {"vid": str(visit_id)},
    )


# ─── RESTRICT: visits → patients ──────────────────────────────────────────────


class TestRestrictConstraintVisitsToPatients:
    def test_cannot_delete_patient_who_has_visits(self, client):
        """Deleting a patient with visits must raise IntegrityError (RESTRICT)."""
        pid = UUID(_create_patient(client))

        # Commit a visit so it's persistent
        sess = TestingSessionLocal()
        try:
            _seed_visit(pid, sess)
            sess.commit()
        finally:
            sess.close()

        # Raw SQL DELETE triggers DB-level RESTRICT → IntegrityError
        sess2 = TestingSessionLocal()
        try:
            with pytest.raises(IntegrityError):
                _raw_delete_patient(sess2, pid)
                sess2.flush()
        finally:
            sess2.rollback()
            sess2.close()

    def test_restrict_prevents_delete_with_multiple_visits(self, client):
        """Even with 3 visits the RESTRICT still fires."""
        pid = UUID(_create_patient(client))

        sess = TestingSessionLocal()
        try:
            for _ in range(3):
                _seed_visit(pid, sess)
            sess.commit()
        finally:
            sess.close()

        sess2 = TestingSessionLocal()
        try:
            with pytest.raises(IntegrityError):
                _raw_delete_patient(sess2, pid)
                sess2.flush()
        finally:
            sess2.rollback()
            sess2.close()

    def test_can_delete_patient_without_any_visits(self, client):
        """RESTRICT only fires when visits exist — patient without visits can be deleted.

        All other patient child tables (medical_profiles, etc.) have ON DELETE CASCADE,
        so raw SQL DELETE cascades cleanly without error.
        """
        pid = UUID(_create_patient(client))

        sess = TestingSessionLocal()
        try:
            _raw_delete_patient(sess, pid)
            sess.commit()  # Must NOT raise
        finally:
            sess.close()

        # Confirm patient is gone
        from app.modules.patient.models import Patient

        sess2 = TestingSessionLocal()
        try:
            assert sess2.query(Patient).filter(Patient.patient_id == pid).first() is None
        finally:
            sess2.close()

    def test_deleting_visits_first_allows_patient_delete(self, client):
        """Once the visit is removed, the patient can be deleted."""
        pid = UUID(_create_patient(client))

        sess = TestingSessionLocal()
        try:
            visit = _seed_visit(pid, sess)
            sess.commit()
            vid = visit.visit_id
        finally:
            sess.close()

        # Delete visit first (raw SQL — triggers CASCADE on vitals if any)
        sess2 = TestingSessionLocal()
        try:
            _raw_delete_visit(sess2, vid)
            sess2.commit()
        finally:
            sess2.close()

        # Now patient delete must succeed
        sess3 = TestingSessionLocal()
        try:
            _raw_delete_patient(sess3, pid)
            sess3.commit()  # Must NOT raise
        finally:
            sess3.close()

    def test_restrict_only_blocks_owning_patient(self, client):
        """RESTRICT on patient A does not affect patient B (no visits)."""
        pid_a = UUID(_create_patient(client))
        pid_b = UUID(_create_patient(client))

        sess = TestingSessionLocal()
        try:
            _seed_visit(pid_a, sess)
            sess.commit()
        finally:
            sess.close()

        # Patient B (no visits) must delete fine
        sess2 = TestingSessionLocal()
        try:
            _raw_delete_patient(sess2, pid_b)
            sess2.commit()
        finally:
            sess2.close()

        # Patient A (has visit) must still raise
        sess3 = TestingSessionLocal()
        try:
            with pytest.raises(IntegrityError):
                _raw_delete_patient(sess3, pid_a)
                sess3.flush()
        finally:
            sess3.rollback()
            sess3.close()


# ─── CASCADE: vitals → visits ─────────────────────────────────────────────────


class TestCascadeConstraintVitalsToVisits:
    def test_deleting_visit_cascades_to_vitals(self, client):
        """ON DELETE CASCADE: removing a visit removes its vitals automatically."""
        pid = UUID(_create_patient(client))

        sess = TestingSessionLocal()
        try:
            visit = _seed_visit(pid, sess)
            vitals = _seed_vitals(visit.visit_id, sess)
            sess.commit()
            vid = visit.visit_id
            vital_id = vitals.vital_id
        finally:
            sess.close()

        # Delete the visit via raw SQL → CASCADE fires on vitals
        sess2 = TestingSessionLocal()
        try:
            _raw_delete_visit(sess2, vid)
            sess2.commit()
        finally:
            sess2.close()

        # Vitals row must be gone
        sess3 = TestingSessionLocal()
        try:
            leftover = sess3.query(Vitals).filter(Vitals.vital_id == vital_id).first()
            assert leftover is None, "Vitals must be deleted when parent visit is deleted"
        finally:
            sess3.close()

    def test_deleting_visit_without_vitals_succeeds(self, client):
        """CASCADE works even when no vitals row exists for the visit."""
        pid = UUID(_create_patient(client))

        sess = TestingSessionLocal()
        try:
            visit = _seed_visit(pid, sess)
            sess.commit()
            vid = visit.visit_id
        finally:
            sess.close()

        sess2 = TestingSessionLocal()
        try:
            _raw_delete_visit(sess2, vid)
            sess2.commit()  # Must not raise
        finally:
            sess2.close()

    def test_cascade_does_not_affect_other_visits_vitals(self, client):
        """Deleting visit A must not cascade into visit B's vitals."""
        pid = UUID(_create_patient(client))

        sess = TestingSessionLocal()
        try:
            v1 = _seed_visit(pid, sess)
            v2 = _seed_visit(pid, sess)
            _seed_vitals(v1.visit_id, sess)
            vit2 = _seed_vitals(v2.visit_id, sess)
            sess.commit()
            vid1 = v1.visit_id
            vit2_id = vit2.vital_id
        finally:
            sess.close()

        # Delete only visit 1
        sess2 = TestingSessionLocal()
        try:
            _raw_delete_visit(sess2, vid1)
            sess2.commit()
        finally:
            sess2.close()

        # Visit 2's vitals must survive
        sess3 = TestingSessionLocal()
        try:
            surviving = sess3.query(Vitals).filter(Vitals.vital_id == vit2_id).first()
            assert surviving is not None, "Vitals for undeleted visit must survive"
        finally:
            sess3.close()

    def test_multiple_vitals_rows_all_cascade(self, client):
        """If a visit has multiple vitals rows they are all cascaded."""
        pid = UUID(_create_patient(client))

        sess = TestingSessionLocal()
        try:
            visit = _seed_visit(pid, sess)
            vit_a = _seed_vitals(visit.visit_id, sess)
            vit_b = _seed_vitals(visit.visit_id, sess)
            sess.commit()
            vid = visit.visit_id
            vit_a_id = vit_a.vital_id
            vit_b_id = vit_b.vital_id
        finally:
            sess.close()

        sess2 = TestingSessionLocal()
        try:
            _raw_delete_visit(sess2, vid)
            sess2.commit()
        finally:
            sess2.close()

        sess3 = TestingSessionLocal()
        try:
            for vital_id in (vit_a_id, vit_b_id):
                assert sess3.query(Vitals).filter(Vitals.vital_id == vital_id).first() is None
        finally:
            sess3.close()

    def test_vitals_visit_id_fk_prevents_orphan_insert(self):
        """Cannot insert a Vitals row that references a non-existent visit."""
        sess = TestingSessionLocal()
        try:
            orphan = Vitals(visit_id=uuid4(), recorded_by=MOCK_USER_ID)
            sess.add(orphan)
            with pytest.raises(IntegrityError):
                sess.flush()
        finally:
            sess.rollback()
            sess.close()

    def test_vitals_deleted_before_visit_still_allows_visit_delete(self, client):
        """Manually deleting vitals first then deleting the visit also succeeds."""
        pid = UUID(_create_patient(client))

        sess = TestingSessionLocal()
        try:
            visit = _seed_visit(pid, sess)
            vitals = _seed_vitals(visit.visit_id, sess)
            sess.commit()
            vid = visit.visit_id
            vital_id = vitals.vital_id
        finally:
            sess.close()

        # Delete vitals manually first
        sess2 = TestingSessionLocal()
        try:
            sess2.execute(
                text("DELETE FROM vitals WHERE vital_id = :vit_id"),
                {"vit_id": str(vital_id)},
            )
            sess2.commit()
        finally:
            sess2.close()

        # Now delete the visit — should succeed
        sess3 = TestingSessionLocal()
        try:
            _raw_delete_visit(sess3, vid)
            sess3.commit()  # Must not raise
        finally:
            sess3.close()

    def test_visit_row_itself_removed_after_cascade_delete(self, client):
        """After deleting a visit via raw SQL, the visit row itself is gone."""
        pid = UUID(_create_patient(client))

        sess = TestingSessionLocal()
        try:
            visit = _seed_visit(pid, sess)
            _seed_vitals(visit.visit_id, sess)
            sess.commit()
            vid = visit.visit_id
        finally:
            sess.close()

        sess2 = TestingSessionLocal()
        try:
            _raw_delete_visit(sess2, vid)
            sess2.commit()
        finally:
            sess2.close()

        sess3 = TestingSessionLocal()
        try:
            assert sess3.query(Visit).filter(Visit.visit_id == vid).first() is None
        finally:
            sess3.close()
