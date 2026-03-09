"""Visit service — orchestration layer.

PR-1:  Class skeleton.
PR-2:  create_visit  (POST /visits)
PR-3:  patch_soap    (PATCH /visits/{id})
PR-4:  finalize_visit (POST /visits/{id}/finalize)
PR-5:  get_patient_visits (GET /patients/{id}/visits)
PR-6:  get_visit_summary  (GET /visits/{id}/summary)
PR-A3: Optimistic-lock conflict detection in patch_soap.
PR-A4: Compliance audit (SELECT / INSERT / UPDATE / FINALIZE / CONFLICT)
       in every mutating and read method.

Audit strategy:
  - Both systems are written: write_audit_log (system-level) + write_compliance_log
    (PHI compliance).  They use independent sessions and never affect the business
    transaction.
  - PHI text fields (chief_complaint, HPI, etc.) are logged as "modified" without
    their content.  Non-PHI fields (status, dates) include before/after values.
  - Conflict attempts (sync_version mismatch) are logged with success=False BEFORE
    the HTTPException is raised, so the audit entry always lands even when the
    request is rejected.
"""

import logging
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.audit import write_audit_log
from app.core.compliance_audit import write_compliance_log
from app.core.logging_context import get_ip_address
from app.modules.visit import repository
from app.modules.visit.models import Visit, Vitals
from app.modules.visit.schemas import (
    SoapPatchUpdate,
    VisitHistoryMeta,
    VisitHistoryResponse,
    VisitResponse,
    VisitStatus,
    VisitSummaryResponse,
    VisitType,
    VisitWithVitalsCreate,
    VisitWithVitalsResponse,
    VitalsResponse,
    WeightUnit,
    HeightUnit,
)

logger = logging.getLogger(__name__)

# ── PHI field set — values are never stored verbatim in audit logs ─────────────
# Changes to these fields are logged as the string "modified" (not the content).
_PHI_TEXT_FIELDS: frozenset[str] = frozenset(
    {
        "chief_complaint",
        "subjective",        # PR-9: S in SOAP
        "objective",         # PR-9: O in SOAP
        "history_present_illness",
        "physical_examination",
        "assessment",
        "plan",
        "note_soap",
        "notes",
    }
)


# ── Internal helpers ───────────────────────────────────────────────────────────


def _calculate_bmi(
    weight: Optional[Decimal],
    weight_unit: Optional[WeightUnit],
    height: Optional[Decimal],
    height_unit: Optional[HeightUnit],
) -> Optional[Decimal]:
    """Return BMI rounded to 1 decimal, or None if any required value is missing."""
    if weight is None or height is None or height == 0:
        return None

    weight_kg = (
        float(weight) * 0.453592
        if weight_unit == WeightUnit.LBS
        else float(weight)
    )
    height_m = (
        float(height) * 0.0254
        if height_unit == HeightUnit.INCHES
        else float(height) / 100.0
    )
    if height_m <= 0:
        return None

    return Decimal(str(round(weight_kg / (height_m**2), 1)))


def _build_change_log(visit: Visit, updates: dict[str, Any]) -> dict[str, Any]:
    """Build a changes dict safe for compliance audit storage.

    PHI text fields  → stored as the string "modified" (no content).
    Non-PHI fields   → stored as {"from": old_value, "to": new_value}.

    This preserves a complete audit trail of which fields changed and their
    non-sensitive before/after values, while preventing PHI accumulation in
    the audit table.
    """
    result: dict[str, Any] = {}
    for field, new_val in updates.items():
        if field in _PHI_TEXT_FIELDS:
            result[field] = "modified"
        else:
            old_val = getattr(visit, field, None)
            result[field] = {
                "from": str(old_val) if old_val is not None else None,
                "to": str(new_val) if new_val is not None else None,
            }
    return result


# ── PR-6: SOAP/Vitals summary formatters ──────────────────────────────────────


def _format_soap_summary(visit: Visit) -> str:
    """Produce a structured plain-text SOAP note from stored fields.

    PR-9: subjective and objective are the canonical SOAP S/O fields.
    history_present_illness and physical_examination are kept as legacy
    fallbacks shown only when the newer fields are absent.
    """
    sections = []
    if visit.chief_complaint:
        sections.append(f"Chief Complaint:\n{visit.chief_complaint}")
    # S — prefer subjective; fall back to history_present_illness
    if visit.subjective:
        sections.append(f"Subjective:\n{visit.subjective}")
    elif visit.history_present_illness:
        sections.append(
            f"History of Present Illness:\n{visit.history_present_illness}"
        )
    # O — prefer objective; fall back to physical_examination
    if visit.objective:
        sections.append(f"Objective:\n{visit.objective}")
    elif visit.physical_examination:
        sections.append(f"Physical Examination:\n{visit.physical_examination}")
    if visit.assessment:
        sections.append(f"Assessment:\n{visit.assessment}")
    if visit.plan:
        sections.append(f"Plan:\n{visit.plan}")
    if not sections:
        return "No SOAP notes recorded."
    return "\n\n".join(sections)


def _format_vitals_summary(vitals: Optional[Vitals]) -> Optional[str]:
    """Return a compact one-line vitals string, or None if no vitals recorded."""
    if vitals is None:
        return None
    parts = []
    if vitals.blood_pressure_systolic and vitals.blood_pressure_diastolic:
        parts.append(
            f"BP: {vitals.blood_pressure_systolic}/{vitals.blood_pressure_diastolic} mmHg"
        )
    if vitals.heart_rate:
        parts.append(f"HR: {vitals.heart_rate} bpm")
    if vitals.respiratory_rate:
        parts.append(f"RR: {vitals.respiratory_rate} /min")
    if vitals.temperature:
        unit_label = (
            vitals.temperature_unit.value if vitals.temperature_unit else ""
        )
        parts.append(f"Temp: {vitals.temperature} {unit_label}".strip())
    if vitals.oxygen_saturation:
        parts.append(f"SpO2: {vitals.oxygen_saturation}%")
    if vitals.bmi:
        parts.append(f"BMI: {vitals.bmi}")
    return " | ".join(parts) if parts else None


# ── Service class ──────────────────────────────────────────────────────────────


class VisitService:
    """Stateless service; all state lives in the DB session passed per call."""

    # ── PR-2 + PR-A4: Create visit ────────────────────────────────────────────

    def create_visit(
        self,
        db: Session,
        data: VisitWithVitalsCreate,
        created_by: UUID,
    ) -> VisitWithVitalsResponse:
        """Create a visit (always Draft) with an optional simultaneous vitals record.

        Validation:
          - patient must exist
          - doctor must exist and have role == 'Doctor'

        Transaction: single commit wraps both visit and vitals inserts.
        Audit: INSERT entry written in independent sessions after commit.
        """
        if not repository.patient_exists(db, data.patient_id):
            raise HTTPException(status_code=404, detail="Patient not found")

        if not repository.doctor_exists_and_is_doctor(db, data.doctor_id):
            raise HTTPException(
                status_code=422,
                detail="doctor_id not found or user does not have the Doctor role",
            )

        visit = Visit(
            patient_id=data.patient_id,
            doctor_id=data.doctor_id,
            visit_date=data.visit_date,
            status=VisitStatus.DRAFT,
            visit_type=data.visit_type,           # PR-9
            chief_complaint=data.chief_complaint,
            subjective=data.subjective,           # PR-9: S in SOAP
            objective=data.objective,             # PR-9: O in SOAP
            history_present_illness=data.history_present_illness,
            physical_examination=data.physical_examination,
            assessment=data.assessment,
            plan=data.plan,
            note_soap=data.note_soap,
            ai_generated=data.ai_generated,
            follow_up_date=data.follow_up_date,
            sync_version=1,
        )
        repository.create_visit(db, visit)

        vitals_orm: Optional[Vitals] = None
        if data.vitals is not None:
            v = data.vitals
            vitals_orm = Vitals(
                visit_id=visit.visit_id,
                blood_pressure_systolic=v.blood_pressure_systolic,
                blood_pressure_diastolic=v.blood_pressure_diastolic,
                heart_rate=v.heart_rate,
                respiratory_rate=v.respiratory_rate,
                temperature=v.temperature,
                temperature_unit=v.temperature_unit,
                oxygen_saturation=v.oxygen_saturation,
                weight=v.weight,
                weight_unit=v.weight_unit,
                height=v.height,
                height_unit=v.height_unit,
                notes=v.notes,
                recorded_by=created_by,
                bmi=_calculate_bmi(v.weight, v.weight_unit, v.height, v.height_unit),
            )
            repository.create_vitals(db, vitals_orm)

        db.commit()
        db.refresh(visit)
        if vitals_orm:
            db.refresh(vitals_orm)

        # ── Dual audit (independent sessions — never affect business tx) ──────
        write_audit_log(
            db,
            user_id=created_by,
            action="CREATE",
            resource_type="visit",
            resource_id=str(visit.visit_id),
            detail=f"Visit created for patient={data.patient_id} by doctor={data.doctor_id}",
        )
        write_compliance_log(
            user_id=created_by,
            action="INSERT",
            table_name="visits",
            record_id=visit.visit_id,
            patient_id=data.patient_id,
            ip_address=get_ip_address(),
            changes={"status": {"to": "Draft"}, "doctor_id": {"to": str(data.doctor_id)}},
            success=True,
        )

        return VisitWithVitalsResponse(
            visit=VisitResponse.model_validate(visit),
            vitals=VitalsResponse.model_validate(vitals_orm) if vitals_orm else None,
        )

    # ── PR-3 + PR-A3 + PR-A4: SOAP PATCH with conflict detection ─────────────

    def patch_soap(
        self,
        db: Session,
        visit_id: UUID,
        data: SoapPatchUpdate,
        updated_by: UUID,
    ) -> VisitResponse:
        """Partially update SOAP narrative fields with optimistic-lock protection.

        Conflict detection (PR-A3):
          If the client sends sync_version AND the DB version has advanced,
          return HTTP 409 and log a CONFLICT audit entry (success=False).

          Clients that do NOT send sync_version bypass conflict detection —
          this preserves backward compatibility with legacy clients.

        Blocked on Finalized visits.
        Status changes are deliberately excluded — use /finalize.
        """
        visit = repository.get_visit_by_id(db, visit_id)
        if visit is None:
            raise HTTPException(status_code=404, detail="Visit not found")

        # ── Optimistic lock check ─────────────────────────────────────────────
        if data.sync_version is not None and visit.sync_version is not None:
            if data.sync_version != visit.sync_version:
                # Log the conflict attempt BEFORE raising — the audit entry
                # must land even when the request is ultimately rejected.
                write_compliance_log(
                    user_id=updated_by,
                    action="CONFLICT",
                    table_name="visits",
                    record_id=visit_id,
                    patient_id=visit.patient_id,
                    ip_address=get_ip_address(),
                    changes={
                        "requested_version": data.sync_version,
                        "db_version": visit.sync_version,
                    },
                    success=False,
                )
                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"Sync conflict: client version {data.sync_version} "
                        f"does not match server version {visit.sync_version}. "
                        "Fetch the latest record and retry."
                    ),
                )

        if visit.status == VisitStatus.FINALIZED:
            raise HTTPException(
                status_code=409,
                detail="Cannot update a finalized visit",
            )

        # Build update set — exclude the conflict-detection token (not a DB column)
        soap_updates = {
            k: v
            for k, v in data.model_dump(exclude={"sync_version"}).items()
            if v is not None
        }
        if not soap_updates:
            raise HTTPException(
                status_code=400,
                detail="No fields provided for update",
            )

        # Capture before-state for compliance audit (PHI fields: flag only)
        change_log = _build_change_log(visit, soap_updates)

        # Increment optimistic-lock version + update sync timestamp
        soap_updates["sync_version"] = (visit.sync_version or 0) + 1
        soap_updates["last_synced_at"] = datetime.now(timezone.utc)

        repository.update_visit_soap(db, visit, soap_updates)
        db.commit()
        db.refresh(visit)

        # ── Dual audit ────────────────────────────────────────────────────────
        write_audit_log(
            db,
            user_id=updated_by,
            action="UPDATE",
            resource_type="visit",
            resource_id=str(visit_id),
            detail=f"SOAP fields updated: {sorted(change_log.keys())}",
        )
        write_compliance_log(
            user_id=updated_by,
            action="UPDATE",
            table_name="visits",
            record_id=visit_id,
            patient_id=visit.patient_id,
            ip_address=get_ip_address(),
            changes=change_log,
            success=True,
        )

        return VisitResponse.model_validate(visit)

    # ── PR-4 + PR-A4: Finalize ────────────────────────────────────────────────

    def finalize_visit(
        self,
        db: Session,
        visit_id: UUID,
        user_id: UUID,
        user_role: str,
        user_email: str,
    ) -> VisitResponse:
        """Set visit status to Finalized.

        Role enforcement: only users with role == 'Doctor' may finalize.
        Enforced at the service layer — independent of any frontend check.

        Guards: already-finalized (409), cancelled (409).
        """
        if user_role != "Doctor":
            raise HTTPException(
                status_code=403,
                detail="Only licensed physicians (role=Doctor) may finalize visits",
            )

        visit = repository.get_visit_by_id(db, visit_id)
        if visit is None:
            raise HTTPException(status_code=404, detail="Visit not found")

        if visit.status == VisitStatus.FINALIZED:
            raise HTTPException(status_code=409, detail="Visit is already finalized")

        if visit.status == VisitStatus.CANCELLED:
            raise HTTPException(
                status_code=409, detail="Cannot finalize a cancelled visit"
            )

        now = datetime.now(timezone.utc)
        repository.finalize_visit(db, visit, finalized_by=user_id, finalized_at=now)
        db.commit()
        db.refresh(visit)

        # ── Dual audit ────────────────────────────────────────────────────────
        write_audit_log(
            db,
            user_id=user_id,
            action="FINALIZE",
            resource_type="visit",
            resource_id=str(visit_id),
            detail=f"Visit finalized by {user_email}",
        )
        write_compliance_log(
            user_id=user_id,
            action="FINALIZE",
            table_name="visits",
            record_id=visit_id,
            patient_id=visit.patient_id,
            ip_address=get_ip_address(),
            changes={
                "status": {"from": "Draft", "to": "Finalized"},
                "finalized_by": {"to": str(user_id)},
                "finalized_at": {"to": str(now)},
            },
            success=True,
        )

        return VisitResponse.model_validate(visit)

    # ── PR-5 + PR-A4: Patient visit history ───────────────────────────────────

    def get_patient_visits(
        self,
        db: Session,
        patient_id: UUID,
        page: int,
        page_size: int,
        user_id: UUID,
    ) -> VisitHistoryResponse:
        """Return a paginated, DESC-sorted visit list for a patient.

        Compliance: logs a SELECT audit entry for every call (HIPAA requirement).
        user_id is required to populate the compliance audit entry.
        """
        from app.modules.patient.models import Patient

        if (
            db.query(Patient.patient_id)
            .filter(Patient.patient_id == patient_id)
            .first()
            is None
        ):
            raise HTTPException(status_code=404, detail="Patient not found")

        skip = (page - 1) * page_size
        visits, total = repository.get_visits_by_patient(
            db, patient_id, skip=skip, limit=page_size
        )

        # ── SELECT audit — metadata only, no PHI payload ─────────────────────
        write_compliance_log(
            user_id=user_id,
            action="SELECT",
            table_name="visits",
            record_id=None,
            patient_id=patient_id,
            ip_address=get_ip_address(),
            changes={"page": page, "page_size": page_size, "total_returned": len(visits)},
            success=True,
        )

        return VisitHistoryResponse(
            visits=[VisitResponse.model_validate(v) for v in visits],
            meta=VisitHistoryMeta(total=total, page=page, page_size=page_size),
        )

    # ── PR-6 + PR-A4: Summary ─────────────────────────────────────────────────

    def get_visit_summary(
        self, db: Session, visit_id: UUID, user_id: UUID
    ) -> VisitSummaryResponse:
        """Generate a structured SOAP summary — read-only.

        Compliance: logs a SELECT audit entry for the visit read.
        user_id is required to populate the compliance audit entry.
        """
        visit = repository.get_visit_by_id(db, visit_id)
        if visit is None:
            raise HTTPException(status_code=404, detail="Visit not found")

        # ── SELECT audit ──────────────────────────────────────────────────────
        write_compliance_log(
            user_id=user_id,
            action="SELECT",
            table_name="visits",
            record_id=visit_id,
            patient_id=visit.patient_id,
            ip_address=get_ip_address(),
            success=True,
        )

        return VisitSummaryResponse(
            visit_id=visit.visit_id,
            patient_id=visit.patient_id,
            visit_date=visit.visit_date,
            status=visit.status,
            soap_summary=_format_soap_summary(visit),
            vitals_summary=_format_vitals_summary(visit.vitals),
        )


visit_service = VisitService()
