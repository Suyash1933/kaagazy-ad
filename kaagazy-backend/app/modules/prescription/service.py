"""Prescription service — orchestration layer."""

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.audit import write_audit_log
from app.modules.prescription import repository
from app.modules.prescription.models import Medication, Prescription
from app.modules.prescription.schemas import (
    PrescriptionCreate,
    PrescriptionObservationUpdate,
    PrescriptionResponse,
    PrescriptionUpdate,
)
from app.modules.visit.repository import get_visit_by_id


class PrescriptionService:

    def create_prescription(
        self,
        db: Session,
        visit_id: UUID,
        data: PrescriptionCreate,
        prescribed_by: UUID,
    ) -> PrescriptionResponse:
        visit = get_visit_by_id(db, visit_id)
        if visit is None:
            raise HTTPException(status_code=404, detail="Visit not found")

        if not data.medications:
            raise HTTPException(
                status_code=422, detail="At least one medication is required"
            )

        prescription = Prescription(
            visit_id=visit_id,
            prescribed_by=prescribed_by,
            status="Draft",
            valid_until=data.valid_until,
            notes=data.notes,
        )
        repository.create_prescription(db, prescription)

        for med_data in data.medications:
            medication = Medication(
                prescription_id=prescription.prescription_id,
                drug_id=med_data.drug_id,
                name=med_data.name,
                dosage=med_data.dosage,
                frequency=med_data.frequency,
                route=med_data.route,
                duration=med_data.duration,
                quantity=med_data.quantity,
                refills_allowed=med_data.refills_allowed,
                instructions=med_data.instructions,
            )
            repository.create_medication(db, medication)

        db.commit()
        db.refresh(prescription)

        write_audit_log(
            db,
            user_id=prescribed_by,
            action="CREATE",
            resource_type="prescription",
            resource_id=str(prescription.prescription_id),
            detail=f"Prescription created for visit={visit_id} with {len(data.medications)} medication(s)",
        )

        return PrescriptionResponse.model_validate(prescription)

    def update_prescription(
        self,
        db: Session,
        visit_id: UUID,
        prescription_id: UUID,
        data: PrescriptionUpdate,
        updated_by: UUID,
    ) -> PrescriptionResponse:
        prescription = repository.get_prescription_by_id(db, prescription_id)
        if prescription is None or prescription.visit_id != visit_id:
            raise HTTPException(status_code=404, detail="Prescription not found")

        from app.modules.prescription.schemas import PrescriptionStatus  # noqa: PLC0415

        if not data.medications:
            # No meds left — soft-discontinue; keep the row for audit trail
            prescription.status = PrescriptionStatus.DISCONTINUED.value
            repository.replace_medications(db, prescription, [])
        else:
            prescription.status = PrescriptionStatus.DRAFT.value
            new_meds = [
                Medication(
                    prescription_id=prescription.prescription_id,
                    drug_id=med.drug_id,
                    name=med.name,
                    dosage=med.dosage,
                    frequency=med.frequency,
                    route=med.route,
                    duration=med.duration,
                    quantity=med.quantity,
                    refills_allowed=med.refills_allowed,
                    instructions=med.instructions,
                )
                for med in data.medications
            ]
            repository.replace_medications(db, prescription, new_meds)

        if data.notes is not None:
            prescription.notes = data.notes
        if data.observation is not None:
            prescription.observation = data.observation
        if data.valid_until is not None:
            prescription.valid_until = data.valid_until

        db.commit()
        db.refresh(prescription)

        write_audit_log(
            db,
            user_id=updated_by,
            action="UPDATE",
            resource_type="prescription",
            resource_id=str(prescription_id),
            detail=(
                f"Prescription updated for visit={visit_id}; "
                f"{len(data.medications)} medication(s); status={prescription.status}"
            ),
        )

        return PrescriptionResponse.model_validate(prescription)

    def patch_observation(
        self,
        db: Session,
        visit_id: UUID,
        prescription_id: UUID,
        data: PrescriptionObservationUpdate,
        updated_by: UUID,
    ) -> PrescriptionResponse:
        prescription = repository.get_prescription_by_id(db, prescription_id)
        if prescription is None or prescription.visit_id != visit_id:
            raise HTTPException(status_code=404, detail="Prescription not found")

        prescription.observation = data.observation
        db.commit()
        db.refresh(prescription)

        write_audit_log(
            db,
            user_id=updated_by,
            action="UPDATE",
            resource_type="prescription",
            resource_id=str(prescription_id),
            detail=f"Observation updated for prescription={prescription_id}",
        )

        return PrescriptionResponse.model_validate(prescription)

    def get_prescriptions_for_visit(
        self,
        db: Session,
        visit_id: UUID,
    ) -> list[PrescriptionResponse]:
        visit = get_visit_by_id(db, visit_id)
        if visit is None:
            raise HTTPException(status_code=404, detail="Visit not found")

        prescriptions = repository.get_prescriptions_by_visit(db, visit_id)
        return [PrescriptionResponse.model_validate(p) for p in prescriptions]


prescription_service = PrescriptionService()
