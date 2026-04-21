"""Visit service — orchestration layer."""

import logging
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.audit import write_audit_log
from app.core.compliance_audit import write_compliance_log
from app.core.constants import ROLE_DOCTOR
from app.core.domain_errors import (
    ConflictError,
    DomainError,
    DomainValidationError,
    ForbiddenError,
    NotFoundError,
)
from app.core.error_messages import (
    DOCTOR_ROLE_REQUIRED,
    INVALID_DOCTOR_ID,
    NO_FIELDS_PROVIDED,
    PATIENT_NOT_FOUND,
    SYNC_CONFLICT,
    VISIT_ALREADY_FINALIZED,
    VISIT_CANCELLED_NO_FINALIZE,
    VISIT_FINALIZED_NO_UPDATE,
    VISIT_NOT_FOUND,
)
from app.core.logging_context import get_ip_address
from app.modules.visit import repository as _default_repo
from app.modules.visit.models import Visit, Vitals
from app.modules.visit.schemas import (
    ClinicalWarning,
    SoapPatchUpdate,
    SyncAction,
    SyncBatchRequest,
    SyncBatchResponse,
    SyncOperationResult,
    VisitHistoryMeta,
    VisitHistoryResponse,
    VisitResponse,
    VisitStatus,
    VisitSummaryResponse,
    VisitWithVitalsCreate,
    VisitWithVitalsResponse,
    VitalsInlineCreate,
    VitalsResponse,
    VitalsWithDateResponse,
    VitalsWithWarningsResponse,
    WeightUnit,
    HeightUnit,
    TemperatureUnit,
)

logger = logging.getLogger(__name__)

# PHI fields — stored as "modified" in audit logs, never verbatim.
_PHI_TEXT_FIELDS: frozenset[str] = frozenset(
    {
        "chief_complaint",
        "subjective",
        "objective",
        "history_present_illness",
        "physical_examination",
        "assessment",
        "plan",
        "note_soap",
        "notes",
    }
)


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
        float(weight) * 0.453592 if weight_unit == WeightUnit.LBS else float(weight)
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
    """Build audit change dict: PHI fields → "modified", others → {from, to}."""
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


def _format_soap_summary(visit: Visit) -> str:
    """Produce a structured plain-text SOAP note from visit fields (fallback)."""
    sections = []
    if visit.chief_complaint:
        sections.append(f"Chief Complaint:\n{visit.chief_complaint}")
    if visit.subjective:
        sections.append(f"Subjective:\n{visit.subjective}")
    elif visit.history_present_illness:
        sections.append(f"History of Present Illness:\n{visit.history_present_illness}")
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


def _format_soap_summary_from_note(note: Any) -> str:
    """Produce a structured SOAP summary from the dedicated soap_notes table fields."""
    sections = []
    if note.chief_complaint:
        sections.append(f"Chief Complaint:\n{note.chief_complaint}")
    if note.hpi:
        sections.append(f"History of Present Illness:\n{note.hpi}")
    if note.ros:
        sections.append(f"Review of Systems:\n{note.ros}")
    if note.physical_exam:
        sections.append(f"Physical Examination:\n{note.physical_exam}")
    if note.lab_results:
        sections.append(f"Lab Results:\n{note.lab_results}")
    if note.primary_dx:
        sections.append(f"Primary Diagnosis:\n{note.primary_dx}")
    if note.differential_dx:
        sections.append(f"Differential Diagnosis:\n{note.differential_dx}")
    if note.clinical_impression:
        sections.append(f"Clinical Impression:\n{note.clinical_impression}")
    if note.medications_text:
        sections.append(f"Medications:\n{note.medications_text}")
    if note.procedures:
        sections.append(f"Procedures:\n{note.procedures}")
    if note.follow_up:
        sections.append(f"Follow-up:\n{note.follow_up}")
    if note.patient_education:
        sections.append(f"Patient Education:\n{note.patient_education}")
    if note.referrals:
        sections.append(f"Referrals:\n{note.referrals}")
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
        unit_label = vitals.temperature_unit.value if vitals.temperature_unit else ""
        parts.append(f"Temp: {vitals.temperature} {unit_label}".strip())
    if vitals.oxygen_saturation:
        parts.append(f"SpO2: {vitals.oxygen_saturation}%")
    if vitals.bmi:
        parts.append(f"BMI: {vitals.bmi}")
    return " | ".join(parts) if parts else None


def _check_clinical_warnings(vitals: Vitals) -> list[ClinicalWarning]:
    """Return out-of-range clinical warnings. Values flagged but NOT blocked."""
    W: list[ClinicalWarning] = []

    def warn(field: str, value: float, message: str, severity: str) -> None:
        W.append(
            ClinicalWarning(
                field=field, value=value, message=message, severity=severity
            )
        )

    sys = vitals.blood_pressure_systolic
    if sys is not None:
        if sys >= 180:
            warn(
                "blood_pressure_systolic",
                sys,
                "Hypertensive crisis: systolic ≥ 180 mmHg",
                "critical",
            )
        elif sys >= 140:
            warn(
                "blood_pressure_systolic",
                sys,
                "Stage 2 hypertension: systolic 140–179 mmHg",
                "warning",
            )
        elif sys < 90:
            warn(
                "blood_pressure_systolic",
                sys,
                "Hypotension: systolic < 90 mmHg",
                "warning",
            )

    dia = vitals.blood_pressure_diastolic
    if dia is not None:
        if dia >= 120:
            warn(
                "blood_pressure_diastolic",
                dia,
                "Hypertensive crisis: diastolic ≥ 120 mmHg",
                "critical",
            )
        elif dia >= 90:
            warn(
                "blood_pressure_diastolic",
                dia,
                "Elevated diastolic ≥ 90 mmHg",
                "warning",
            )
        elif dia < 60:
            warn(
                "blood_pressure_diastolic",
                dia,
                "Hypotension: diastolic < 60 mmHg",
                "warning",
            )

    hr = vitals.heart_rate
    if hr is not None:
        if hr > 120:
            warn("heart_rate", hr, "Tachycardia: HR > 120 bpm", "warning")
        elif hr < 50:
            warn("heart_rate", hr, "Bradycardia: HR < 50 bpm", "warning")

    temp = vitals.temperature
    if temp is not None:
        t = float(temp)
        t_c = (
            (t - 32) * 5 / 9
            if vitals.temperature_unit == TemperatureUnit.FAHRENHEIT
            else t
        )
        if t_c >= 39.5:
            warn("temperature", t, "High fever: ≥ 39.5 °C", "critical")
        elif t_c >= 38.0:
            warn("temperature", t, "Fever: 38.0–39.4 °C", "warning")
        elif t_c < 36.0:
            warn("temperature", t, "Hypothermia: < 36.0 °C", "warning")

    spo2 = vitals.oxygen_saturation
    if spo2 is not None:
        if spo2 < 90:
            warn("oxygen_saturation", spo2, "Severe hypoxemia: SpO2 < 90%", "critical")
        elif spo2 < 95:
            warn(
                "oxygen_saturation",
                spo2,
                "Mild-moderate hypoxemia: SpO2 90–94%",
                "warning",
            )

    gluc = vitals.blood_sugar
    if gluc is not None:
        g = float(gluc)
        if g >= 400:
            warn(
                "blood_sugar",
                g,
                "Severe hyperglycemia: glucose ≥ 400 mg/dL",
                "critical",
            )
        elif g >= 250:
            warn("blood_sugar", g, "Hyperglycemia: glucose 250–399 mg/dL", "warning")
        elif g < 70:
            warn("blood_sugar", g, "Hypoglycemia: glucose < 70 mg/dL", "warning")

    return W


class VisitService:
    def __init__(self, repo=_default_repo):
        self.repo = repo

    def create_visit(
        self,
        db: Session,
        data: VisitWithVitalsCreate,
        created_by: UUID,
    ) -> VisitWithVitalsResponse:
        if not self.repo.patient_exists(db, data.patient_id):
            raise NotFoundError(PATIENT_NOT_FOUND)

        if not self.repo.doctor_exists_and_is_doctor(db, data.doctor_id):
            raise DomainValidationError(INVALID_DOCTOR_ID)

        visit = Visit(
            patient_id=data.patient_id,
            doctor_id=data.doctor_id,
            visit_date=data.visit_date,
            status=VisitStatus.DRAFT,
            visit_type=data.visit_type,
            chief_complaint=data.chief_complaint,
            subjective=data.subjective,
            objective=data.objective,
            history_present_illness=data.history_present_illness,
            physical_examination=data.physical_examination,
            assessment=data.assessment,
            plan=data.plan,
            note_soap=data.note_soap,
            notes=data.notes,
            lab_tests=data.lab_tests,
            advice=data.advice,
            ai_generated=data.ai_generated,
            follow_up_date=data.follow_up_date,
            sync_version=1,
        )
        self.repo.create_visit(db, visit)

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
                recorded_by=created_by,
                bmi=_calculate_bmi(v.weight, v.weight_unit, v.height, v.height_unit)
                or v.bmi,
            )
            self.repo.create_vitals(db, vitals_orm)

        db.commit()
        db.refresh(visit)
        if vitals_orm:
            db.refresh(vitals_orm)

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
            changes={
                "status": {"to": "Draft"},
                "doctor_id": {"to": str(data.doctor_id)},
            },
            success=True,
        )

        return VisitWithVitalsResponse(
            visit=VisitResponse.model_validate(visit),
            vitals=VitalsResponse.model_validate(vitals_orm) if vitals_orm else None,
        )

    def patch_soap(
        self,
        db: Session,
        visit_id: UUID,
        data: SoapPatchUpdate,
        updated_by: UUID,
    ) -> VisitResponse:
        visit = self.repo.get_visit_by_id(db, visit_id)
        if visit is None:
            raise NotFoundError(VISIT_NOT_FOUND)

        if data.sync_version is not None and visit.sync_version is not None:
            if data.sync_version != visit.sync_version:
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
                raise ConflictError(
                    SYNC_CONFLICT.format(
                        client=data.sync_version,
                        server=visit.sync_version,
                    )
                )

        if visit.status == VisitStatus.FINALIZED:
            raise ConflictError(VISIT_FINALIZED_NO_UPDATE)

        soap_updates = {
            k: v
            for k, v in data.model_dump(exclude={"sync_version", "vitals"}).items()
            if v is not None
        }
        if not soap_updates and data.vitals is None:
            raise DomainError(NO_FIELDS_PROVIDED)

        change_log = _build_change_log(visit, soap_updates)

        soap_updates["sync_version"] = (visit.sync_version or 0) + 1
        soap_updates["last_synced_at"] = datetime.now(timezone.utc)

        if soap_updates:
            self.repo.update_visit_fields(db, visit, soap_updates)

        if data.vitals is not None:
            v = data.vitals
            vitals_fields = {
                k: val for k, val in v.model_dump().items() if val is not None
            }
            vitals_fields["bmi"] = (
                _calculate_bmi(v.weight, v.weight_unit, v.height, v.height_unit)
                or v.bmi
            )
            self.repo.upsert_vitals(db, visit.visit_id, vitals_fields, updated_by)

        db.commit()
        db.refresh(visit)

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

    def finalize_visit(
        self,
        db: Session,
        visit_id: UUID,
        user_id: UUID,
        user_role: str,
        user_email: str,
    ) -> VisitResponse:
        if user_role != ROLE_DOCTOR:
            raise ForbiddenError(DOCTOR_ROLE_REQUIRED)

        visit = self.repo.get_visit_by_id(db, visit_id)
        if visit is None:
            raise NotFoundError(VISIT_NOT_FOUND)

        if visit.status == VisitStatus.FINALIZED:
            raise ConflictError(VISIT_ALREADY_FINALIZED)

        if visit.status == VisitStatus.CANCELLED:
            raise ConflictError(VISIT_CANCELLED_NO_FINALIZE)

        now = datetime.now(timezone.utc)
        self.repo.finalize_visit(db, visit, finalized_by=user_id, finalized_at=now)
        db.commit()
        db.refresh(visit)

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

    def get_patient_visits(
        self,
        db: Session,
        patient_id: UUID,
        page: int,
        page_size: int,
        user_id: UUID,
    ) -> VisitHistoryResponse:
        from app.modules.patient.models import Patient

        if (
            db.query(Patient.patient_id)
            .filter(Patient.patient_id == patient_id)
            .first()
            is None
        ):
            raise NotFoundError(PATIENT_NOT_FOUND)

        skip = (page - 1) * page_size
        visits, total = self.repo.get_visits_by_patient(
            db, patient_id, skip=skip, limit=page_size
        )

        write_compliance_log(
            user_id=user_id,
            action="SELECT",
            table_name="visits",
            record_id=None,
            patient_id=patient_id,
            ip_address=get_ip_address(),
            changes={
                "page": page,
                "page_size": page_size,
                "total_returned": len(visits),
            },
            success=True,
        )

        return VisitHistoryResponse(
            visits=[VisitResponse.model_validate(v) for v in visits],
            meta=VisitHistoryMeta(total=total, page=page, page_size=page_size),
        )

    def get_visit_full(
        self, db: Session, visit_id: UUID, user_id: UUID
    ) -> VisitWithVitalsResponse:
        visit = self.repo.get_visit_by_id(db, visit_id)
        if visit is None:
            raise NotFoundError(VISIT_NOT_FOUND)
        return VisitWithVitalsResponse(
            visit=VisitResponse.model_validate(visit),
            vitals=VitalsResponse.model_validate(visit.vitals)
            if visit.vitals
            else None,
        )

    def record_vitals(
        self,
        db: Session,
        visit_id: UUID,
        data: VitalsInlineCreate,
        recorded_by: UUID,
    ) -> VitalsWithWarningsResponse:
        visit = self.repo.get_visit_by_id(db, visit_id)
        if visit is None:
            raise NotFoundError(VISIT_NOT_FOUND)

        vitals_fields = {k: v for k, v in data.model_dump().items() if v is not None}
        vitals_fields["bmi"] = (
            _calculate_bmi(data.weight, data.weight_unit, data.height, data.height_unit)
            or data.bmi
        )

        vitals = self.repo.upsert_vitals(db, visit_id, vitals_fields, recorded_by)
        db.commit()
        db.refresh(vitals)

        return VitalsWithWarningsResponse(
            vitals=VitalsResponse.model_validate(vitals),
            warnings=_check_clinical_warnings(vitals),
        )

    def get_vitals_trend(
        self,
        db: Session,
        patient_id: UUID,
        limit: int = 12,
    ) -> list[VitalsWithDateResponse]:
        from app.modules.patient.models import Patient

        if (
            db.query(Patient.patient_id)
            .filter(Patient.patient_id == patient_id)
            .first()
            is None
        ):
            raise NotFoundError(PATIENT_NOT_FOUND)

        rows = self.repo.get_vitals_trend_by_patient(db, patient_id, limit)
        result = [
            VitalsWithDateResponse(
                vital_id=vitals.vital_id,
                visit_id=vitals.visit_id,
                visit_date=visit_date,
                blood_pressure_systolic=vitals.blood_pressure_systolic,
                blood_pressure_diastolic=vitals.blood_pressure_diastolic,
                heart_rate=vitals.heart_rate,
                respiratory_rate=vitals.respiratory_rate,
                temperature=vitals.temperature,
                temperature_unit=vitals.temperature_unit,
                oxygen_saturation=vitals.oxygen_saturation,
                weight=vitals.weight,
                weight_unit=vitals.weight_unit,
                height=vitals.height,
                height_unit=vitals.height_unit,
                bmi=vitals.bmi,
                blood_sugar=vitals.blood_sugar,
            )
            for vitals, visit_date in rows
        ]
        # Return in chronological order (oldest first) for chart rendering
        return list(reversed(result))

    def get_visit_summary(
        self, db: Session, visit_id: UUID, user_id: UUID
    ) -> VisitSummaryResponse:
        visit = self.repo.get_visit_by_id(db, visit_id)
        if visit is None:
            raise NotFoundError(VISIT_NOT_FOUND)

        write_compliance_log(
            user_id=user_id,
            action="SELECT",
            table_name="visits",
            record_id=visit_id,
            patient_id=visit.patient_id,
            ip_address=get_ip_address(),
            success=True,
        )

        # Prefer the detailed soap_notes record; fall back to visit-level fields
        from app.modules.soap_note import repository as soap_repo

        soap_note = soap_repo.get_by_visit(db, visit_id)
        soap_summary = (
            _format_soap_summary_from_note(soap_note)
            if soap_note is not None
            else _format_soap_summary(visit)
        )

        return VisitSummaryResponse(
            visit_id=visit.visit_id,
            patient_id=visit.patient_id,
            visit_date=visit.visit_date,
            status=visit.status,
            soap_summary=soap_summary,
            vitals_summary=_format_vitals_summary(visit.vitals),
        )

    def sync_batch(
        self,
        db: Session,
        request: SyncBatchRequest,
        user_id: UUID,
        user_role: str,
        user_email: str,
    ) -> SyncBatchResponse:
        """Process a batch of offline operations atomically.

        Each operation is applied independently so one conflict does not block
        the rest.  Results are returned in the same order as the input.
        """
        results: list[SyncOperationResult] = []

        for op in request.operations:
            try:
                if op.action == SyncAction.create:
                    payload = VisitWithVitalsCreate(**op.payload)
                    resp = self.create_visit(db, payload, user_id)
                    results.append(
                        SyncOperationResult(
                            client_id=op.client_id,
                            success=True,
                            visit_id=str(resp.visit.visit_id),
                            sync_version=resp.visit.sync_version,
                        )
                    )

                elif op.action == SyncAction.patch:
                    if not op.visit_id:
                        raise DomainError("visit_id required for patch")
                    payload = SoapPatchUpdate(**op.payload)
                    resp = self.patch_soap(db, UUID(op.visit_id), payload, user_id)
                    results.append(
                        SyncOperationResult(
                            client_id=op.client_id,
                            success=True,
                            visit_id=op.visit_id,
                            sync_version=resp.sync_version,
                        )
                    )

                elif op.action == SyncAction.finalize:
                    if not op.visit_id:
                        raise DomainError("visit_id required for finalize")
                    resp = self.finalize_visit(
                        db, UUID(op.visit_id), user_id, user_role, user_email
                    )
                    results.append(
                        SyncOperationResult(
                            client_id=op.client_id,
                            success=True,
                            visit_id=op.visit_id,
                            sync_version=resp.sync_version,
                        )
                    )

            except DomainError as exc:
                results.append(
                    SyncOperationResult(
                        client_id=op.client_id,
                        success=False,
                        visit_id=op.visit_id,
                        conflict=isinstance(exc, ConflictError),
                        error=exc.message,
                    )
                )
            except Exception as exc:
                logger.error("sync_batch unexpected error: %s", exc, exc_info=True)
                results.append(
                    SyncOperationResult(
                        client_id=op.client_id,
                        success=False,
                        visit_id=op.visit_id,
                        conflict=False,
                        error="Internal error",
                    )
                )

        synced = sum(1 for r in results if r.success)
        conflicts = sum(1 for r in results if not r.success and r.conflict)
        failed = sum(1 for r in results if not r.success and not r.conflict)

        write_audit_log(
            db,
            user_id=user_id,
            action="SYNC",
            resource_type="visit",
            resource_id=request.device_id,
            detail=(
                f"Offline sync batch from device={request.device_id}: "
                f"{len(request.operations)} ops — "
                f"{synced} synced, {conflicts} conflicts, {failed} failed"
            ),
        )

        return SyncBatchResponse(
            results=results,
            server_timestamp=datetime.now(timezone.utc),
            synced=synced,
            conflicts=conflicts,
            failed=failed,
        )


visit_service = VisitService()
