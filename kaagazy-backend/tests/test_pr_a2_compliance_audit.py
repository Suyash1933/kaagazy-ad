"""Tests for PR-A2: ComplianceAuditLog model + write_compliance_log function.

Covers:
- Model structure (table name, columns, no FK on patient_id)
- write_compliance_log for every action type
- success=False entries
- JSONB changes stored and retrieved correctly
- Failure in audit write never raises (non-blocking guarantee)
- Independent session behaviour — audit commits regardless of caller state
"""

from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest

from app.core.compliance_audit import ComplianceAuditLog, write_compliance_log
from tests.conftest import TestingSessionLocal


# ─────────────────────────────────────────────────────────────────────────────
# Model structure tests
# ─────────────────────────────────────────────────────────────────────────────


class TestComplianceAuditLogModel:
    def test_table_name(self):
        assert ComplianceAuditLog.__tablename__ == "compliance_audit_logs"

    def test_required_columns_exist(self):
        cols = {c.key for c in ComplianceAuditLog.__table__.columns}
        for col in ("log_id", "user_id", "action", "timestamp", "success"):
            assert col in cols, f"Required column '{col}' missing from compliance_audit_logs"

    def test_optional_columns_exist(self):
        cols = {c.key for c in ComplianceAuditLog.__table__.columns}
        for col in ("table_name", "record_id", "patient_id", "ip_address", "changes"):
            assert col in cols, f"Optional column '{col}' missing from compliance_audit_logs"

    def test_success_column_default_is_true(self):
        col = ComplianceAuditLog.__table__.columns["success"]
        assert col.default.arg is True

    def test_patient_id_has_no_foreign_key(self):
        """patient_id must NOT carry a DB-level FK so audit rows survive patient deletions."""
        col = ComplianceAuditLog.__table__.columns["patient_id"]
        assert len(col.foreign_keys) == 0, (
            "patient_id must not have a FK — audit trail must outlive patient records"
        )

    def test_user_id_column_is_indexed(self):
        col = ComplianceAuditLog.__table__.columns["user_id"]
        assert col.index is True

    def test_action_column_max_length(self):
        col = ComplianceAuditLog.__table__.columns["action"]
        assert col.type.length == 50

    def test_ip_address_column_max_length(self):
        col = ComplianceAuditLog.__table__.columns["ip_address"]
        assert col.type.length == 50

    def test_log_id_is_primary_key(self):
        col = ComplianceAuditLog.__table__.columns["log_id"]
        assert col.primary_key is True

    def test_timestamp_is_indexed(self):
        col = ComplianceAuditLog.__table__.columns["timestamp"]
        assert col.index is True

    def test_patient_id_is_indexed(self):
        col = ComplianceAuditLog.__table__.columns["patient_id"]
        assert col.index is True


# ─────────────────────────────────────────────────────────────────────────────
# write_compliance_log — successful writes
# ─────────────────────────────────────────────────────────────────────────────


class TestWriteComplianceLogSuccess:
    """Each test queries via a fresh session to see the committed rows."""

    @pytest.fixture(autouse=True)
    def _patch_session(self):
        """Redirect write_compliance_log to the test DB (not kaagazy_dev)."""
        import unittest.mock as mock
        from tests.conftest import TestingSessionLocal as TestSL
        with mock.patch("app.core.db.SessionLocal", TestSL):
            yield

    def _query_by_user(self, user_id):
        sess = TestingSessionLocal()
        try:
            return sess.query(ComplianceAuditLog).filter_by(user_id=user_id).first()
        finally:
            sess.close()

    def _count_by_user(self, user_id):
        sess = TestingSessionLocal()
        try:
            return sess.query(ComplianceAuditLog).filter_by(user_id=user_id).count()
        finally:
            sess.close()

    def test_select_entry_written(self):
        uid = uuid4()
        pid = uuid4()
        write_compliance_log(
            user_id=uid,
            action="SELECT",
            table_name="patients",
            record_id=pid,
            patient_id=pid,
            ip_address="192.168.1.1",
            success=True,
        )
        entry = self._query_by_user(uid)
        assert entry is not None
        assert entry.action == "SELECT"
        assert entry.table_name == "patients"
        assert entry.record_id == pid
        assert entry.patient_id == pid
        assert entry.ip_address == "192.168.1.1"
        assert entry.success is True

    def test_insert_entry_with_changes(self):
        uid = uuid4()
        changes = {"status": {"to": "Draft"}, "doctor_id": {"to": "abc-123"}}
        write_compliance_log(
            user_id=uid,
            action="INSERT",
            table_name="visits",
            changes=changes,
            success=True,
        )
        entry = self._query_by_user(uid)
        assert entry is not None
        assert entry.changes["status"]["to"] == "Draft"
        assert entry.changes["doctor_id"]["to"] == "abc-123"

    def test_update_entry(self):
        uid = uuid4()
        write_compliance_log(
            user_id=uid,
            action="UPDATE",
            table_name="visits",
            changes={"chief_complaint": "modified", "follow_up_date": {"from": None, "to": "2026-03-01"}},
            success=True,
        )
        entry = self._query_by_user(uid)
        assert entry.action == "UPDATE"
        assert entry.changes["chief_complaint"] == "modified"

    def test_finalize_entry(self):
        uid = uuid4()
        write_compliance_log(
            user_id=uid,
            action="FINALIZE",
            table_name="visits",
            changes={"status": {"from": "Draft", "to": "Finalized"}},
            success=True,
        )
        entry = self._query_by_user(uid)
        assert entry.action == "FINALIZE"

    def test_conflict_entry_success_false(self):
        uid = uuid4()
        write_compliance_log(
            user_id=uid,
            action="CONFLICT",
            table_name="visits",
            changes={"requested_version": 1, "db_version": 3},
            success=False,
        )
        entry = self._query_by_user(uid)
        assert entry is not None
        assert entry.success is False
        assert entry.changes["requested_version"] == 1
        assert entry.changes["db_version"] == 3

    def test_failed_entry_success_false(self):
        uid = uuid4()
        write_compliance_log(
            user_id=uid,
            action="FAILED",
            table_name="visits",
            success=False,
        )
        entry = self._query_by_user(uid)
        assert entry.success is False
        assert entry.action == "FAILED"

    def test_delete_entry(self):
        uid = uuid4()
        write_compliance_log(user_id=uid, action="DELETE", table_name="patients", success=True)
        entry = self._query_by_user(uid)
        assert entry.action == "DELETE"

    def test_minimal_args_only_user_id_and_action(self):
        uid = uuid4()
        write_compliance_log(user_id=uid, action="SELECT")
        entry = self._query_by_user(uid)
        assert entry is not None
        assert entry.record_id is None
        assert entry.patient_id is None
        assert entry.table_name is None
        assert entry.changes is None
        assert entry.success is True  # default

    def test_empty_ip_address_stored(self):
        uid = uuid4()
        write_compliance_log(user_id=uid, action="SELECT", ip_address="")
        entry = self._query_by_user(uid)
        assert entry.ip_address == ""

    def test_timestamp_auto_populated(self):
        uid = uuid4()
        write_compliance_log(user_id=uid, action="SELECT")
        entry = self._query_by_user(uid)
        assert entry.timestamp is not None

    def test_log_id_auto_uuid(self):
        uid = uuid4()
        write_compliance_log(user_id=uid, action="SELECT")
        entry = self._query_by_user(uid)
        assert entry.log_id is not None

    def test_multiple_entries_same_patient(self):
        pid = uuid4()
        for _ in range(6):
            write_compliance_log(
                user_id=uuid4(),
                action="SELECT",
                table_name="visits",
                patient_id=pid,
                success=True,
            )
        sess = TestingSessionLocal()
        try:
            count = sess.query(ComplianceAuditLog).filter_by(patient_id=pid).count()
        finally:
            sess.close()
        assert count == 6

    def test_all_seven_action_types_stored(self):
        """Every action type the spec calls for must persist without error."""
        actions = ["SELECT", "INSERT", "UPDATE", "DELETE", "FINALIZE", "CONFLICT", "FAILED"]
        marker = uuid4()  # use ip_address as a unique marker to count our rows
        for action in actions:
            write_compliance_log(
                user_id=uuid4(),
                action=action,
                ip_address=str(marker),
                success=(action not in ("CONFLICT", "FAILED")),
            )
        sess = TestingSessionLocal()
        try:
            count = sess.query(ComplianceAuditLog).filter_by(ip_address=str(marker)).count()
        finally:
            sess.close()
        assert count == len(actions)

    def test_jsonb_nested_structure_preserved(self):
        uid = uuid4()
        changes = {
            "status": {"from": "Draft", "to": "Finalized"},
            "nested": {"deep": {"value": 42}},
        }
        write_compliance_log(user_id=uid, action="UPDATE", changes=changes)
        entry = self._query_by_user(uid)
        assert entry.changes["nested"]["deep"]["value"] == 42


# ─────────────────────────────────────────────────────────────────────────────
# Non-blocking guarantee — broken audit must NEVER raise
# ─────────────────────────────────────────────────────────────────────────────


class TestWriteComplianceLogNonBlocking:
    def test_db_add_error_does_not_raise(self):
        # SessionLocal is a local import inside write_compliance_log → patch at source
        bad_session = MagicMock()
        bad_session.add.side_effect = RuntimeError("connection refused")
        bad_session.rollback = MagicMock()
        bad_session.close = MagicMock()
        with patch("app.core.db.SessionLocal", return_value=bad_session):
            write_compliance_log(user_id=uuid4(), action="SELECT", success=True)
        bad_session.rollback.assert_called_once()
        bad_session.close.assert_called_once()

    def test_db_commit_error_does_not_raise(self):
        bad_session = MagicMock()
        bad_session.add = MagicMock()
        bad_session.commit.side_effect = Exception("disk full")
        bad_session.rollback = MagicMock()
        bad_session.close = MagicMock()
        with patch("app.core.db.SessionLocal", return_value=bad_session):
            write_compliance_log(user_id=uuid4(), action="INSERT")
        bad_session.rollback.assert_called_once()
        bad_session.close.assert_called_once()

    def test_session_always_closed_on_success(self):
        mock_session = MagicMock()
        mock_session.add = MagicMock()
        mock_session.commit = MagicMock()
        mock_session.close = MagicMock()
        with patch("app.core.db.SessionLocal", return_value=mock_session):
            write_compliance_log(user_id=uuid4(), action="SELECT")
        mock_session.close.assert_called_once()

    def test_session_always_closed_on_failure(self):
        bad_session = MagicMock()
        bad_session.add.side_effect = ValueError("bad data")
        bad_session.rollback = MagicMock()
        bad_session.close = MagicMock()
        with patch("app.core.db.SessionLocal", return_value=bad_session):
            write_compliance_log(user_id=uuid4(), action="SELECT")
        bad_session.close.assert_called_once()
