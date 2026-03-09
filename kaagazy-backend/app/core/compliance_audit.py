"""Compliance-grade audit logging for patient data access (PHI).

This module is ADDITIVE to the existing app/core/audit.py (which handles
system-level events like CREATE/UPDATE/FINALIZE).

compliance_audit_logs captures the FULL compliance surface:
  - SELECT  — every read of patient data (for HIPAA/audit readiness)
  - INSERT  — record creation
  - UPDATE  — mutations with before/after field change log
  - DELETE  — deletions
  - FINALIZE — clinical finalizations
  - CONFLICT — optimistic-lock conflicts (success=False)
  - FAILED  — any failed operation with error context (success=False)

Key design principles:
  1. Independent session — never joins or rolls back the caller's transaction.
  2. Never raises — a broken audit path MUST NOT cascade into a failed business
     operation.  All exceptions are caught and logged to the application logger.
  3. PHI segregation — callers are responsible for passing only non-PHI content
     in the changes dict.  See visit/service.py _build_change_log() for the
     standard approach (PHI text fields get the string "modified").
  4. No FK on patient_id — the audit record is immutable and must survive
     patient deletions.  A DB-level FK would allow cascade-deletion of the
     audit trail, which violates legal retention requirements.
  5. JSONB changes — indexed in PostgreSQL; supports partial-path queries for
     compliance investigations.
"""

import logging
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import Boolean, Column, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID

from app.core.db import Base

logger = logging.getLogger(__name__)


# ── Model ─────────────────────────────────────────────────────────────────────


class ComplianceAuditLog(Base):
    """Maps to the compliance_audit_logs table.

    Created by Base.metadata.create_all() on first startup.
    """

    __tablename__ = "compliance_audit_logs"

    log_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)

    # Who performed the action (always required)
    user_id = Column(PG_UUID(as_uuid=True), nullable=False, index=True)

    # What action was performed
    # Allowed values: SELECT, INSERT, UPDATE, DELETE, LOGIN, FINALIZE, CONFLICT, FAILED
    action = Column(String(50), nullable=False, index=True)

    # Which table was accessed/modified
    table_name = Column(String(100), nullable=True)

    # PK of the record that was accessed (nullable for list/aggregate operations)
    record_id = Column(PG_UUID(as_uuid=True), nullable=True)

    # Patient context — NOT a DB-level FK (see module docstring).
    # Indexed for compliance queries: "show all access to patient X".
    patient_id = Column(PG_UUID(as_uuid=True), nullable=True, index=True)

    # Source IP address of the request (from RequestLoggingMiddleware context var)
    ip_address = Column(String(50), nullable=True)

    # Before/after values for UPDATE; conflict details for CONFLICT.
    # PHI text fields are stored as the string "modified" (never the content).
    changes = Column(JSONB, nullable=True)

    # When the action occurred — indexed for date-range compliance queries.
    timestamp = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    # Whether the operation succeeded.
    # success=False entries are NEVER suppressed — they provide the audit trail
    # for failed attempts (conflicts, permission errors, validation failures).
    success = Column(Boolean, default=True, nullable=False)


# ── Write helper ──────────────────────────────────────────────────────────────


def write_compliance_log(
    *,
    user_id: UUID,
    action: str,
    table_name: Optional[str] = None,
    record_id: Optional[UUID] = None,
    patient_id: Optional[UUID] = None,
    ip_address: Optional[str] = None,
    changes: Optional[dict[str, Any]] = None,
    success: bool = True,
) -> None:
    """Persist a compliance audit entry.

    Args are keyword-only to prevent argument transposition bugs at call sites.

    Uses an independent SessionLocal() so this function:
      - NEVER joins the caller's transaction
      - NEVER rolls back the caller's transaction on failure
      - Has zero impact on the business operation's latency (no two-phase commit)

    On failure: logs the error at ERROR level and returns silently.
    """
    from app.core.db import SessionLocal  # local import avoids circular dep

    audit_db = SessionLocal()
    try:
        entry = ComplianceAuditLog(
            user_id=user_id,
            action=action,
            table_name=table_name,
            record_id=record_id,
            patient_id=patient_id,
            ip_address=ip_address or "",
            changes=changes,
            success=success,
        )
        audit_db.add(entry)
        audit_db.commit()
    except Exception:
        audit_db.rollback()
        logger.error(
            "Failed to write compliance audit log: action=%s user_id=%s success=%s",
            action,
            user_id,
            success,
            exc_info=True,
        )
    finally:
        audit_db.close()
