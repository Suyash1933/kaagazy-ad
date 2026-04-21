"""Drug Master service — orchestration layer."""

from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.core.audit import write_audit_log
from app.core.constants import ROLE_ADMIN
from app.core.domain_errors import ConflictError, ForbiddenError, NotFoundError
from app.core.error_messages import (
    DRUG_DUPLICATE,
    DRUG_NOT_FOUND,
    GLOBAL_DRUG_ADMIN_ONLY,
)
from app.modules.drug import repository
from app.modules.prescription.models import DrugMaster
from app.modules.drug.schemas import (
    DrugCreate,
    DrugResponse,
    DrugSearchResult,
    DrugUpdate,
)


class DrugService:

    def search(
        self,
        db: Session,
        q: str,
        clinic_id: Optional[UUID],
    ) -> list[DrugSearchResult]:
        drugs = repository.search_drugs(db, q=q, clinic_id=clinic_id)
        return [DrugSearchResult.model_validate(d) for d in drugs]

    def list_all(
        self,
        db: Session,
        clinic_id: Optional[UUID],
        skip: int,
        limit: int,
    ) -> list[DrugResponse]:
        drugs = repository.list_drugs(db, clinic_id=clinic_id, skip=skip, limit=limit)
        return [DrugResponse.model_validate(d) for d in drugs]

    def get(self, db: Session, drug_id: UUID) -> DrugResponse:
        drug = repository.get_drug_by_id(db, drug_id)
        if drug is None:
            raise NotFoundError(DRUG_NOT_FOUND)
        return DrugResponse.model_validate(drug)

    def create(
        self,
        db: Session,
        data: DrugCreate,
        actor_user_id: UUID,
        actor_role: str,
        actor_clinic_id: Optional[UUID],
    ) -> DrugResponse:
        # Only admins can create global (INF-level) drugs
        if data.clinic_id is None and actor_role != ROLE_ADMIN:
            raise ForbiddenError(GLOBAL_DRUG_ADMIN_ONLY)

        # Clinic-specific drugs must belong to the actor's own clinic
        if data.clinic_id is not None and data.clinic_id != actor_clinic_id:
            raise ForbiddenError("You can only add custom drugs for your own clinic.")

        duplicate = repository.get_duplicate(
            db,
            generic_name=data.generic_name,
            strength=data.strength,
            clinic_id=data.clinic_id,
        )
        if duplicate:
            raise ConflictError(DRUG_DUPLICATE)

        drug = DrugMaster(
            drug_id=uuid4(),
            drug_name=data.drug_name,
            generic_name=data.generic_name,
            drug_type=data.drug_type.value,
            manufacturer=data.manufacturer,
            strength=data.strength,
            unit=data.unit,
            is_controlled_substance=data.is_controlled_substance,
            clinic_id=data.clinic_id,
        )
        repository.create_drug(db, drug)
        db.commit()
        db.refresh(drug)
        write_audit_log(
            db,
            user_id=actor_user_id,
            action="drug.create",
            resource_type="drug",
            resource_id=str(drug.drug_id),
            detail=f"Created drug '{drug.drug_name}' ({drug.generic_name} {drug.strength})",
        )
        return DrugResponse.model_validate(drug)

    def update(
        self,
        db: Session,
        drug_id: UUID,
        data: DrugUpdate,
        actor_user_id: UUID,
        actor_role: str,
        actor_clinic_id: Optional[UUID],
    ) -> DrugResponse:
        drug = repository.get_drug_by_id(db, drug_id)
        if drug is None:
            raise NotFoundError(DRUG_NOT_FOUND)

        # Global drug → admin only
        if drug.clinic_id is None and actor_role != ROLE_ADMIN:
            raise ForbiddenError(GLOBAL_DRUG_ADMIN_ONLY)

        # Clinic drug → must belong to actor's clinic
        if drug.clinic_id is not None and drug.clinic_id != actor_clinic_id:
            raise ForbiddenError("You can only edit drugs from your own clinic.")

        updates = data.model_dump(exclude_none=True)

        # Dedup check if name or strength changed
        new_generic = updates.get("generic_name", drug.generic_name)
        new_strength = updates.get("strength", drug.strength)
        if "generic_name" in updates or "strength" in updates:
            duplicate = repository.get_duplicate(
                db,
                generic_name=new_generic,
                strength=new_strength,
                clinic_id=drug.clinic_id,
                exclude_id=drug_id,
            )
            if duplicate:
                raise ConflictError(DRUG_DUPLICATE)

        if "drug_type" in updates:
            updates["drug_type"] = updates["drug_type"].value

        repository.update_drug(db, drug, updates)
        db.commit()
        db.refresh(drug)
        write_audit_log(
            db,
            user_id=actor_user_id,
            action="drug.update",
            resource_type="drug",
            resource_id=str(drug.drug_id),
            detail=f"Updated drug '{drug.drug_name}'; fields changed: {list(updates.keys())}",
        )
        return DrugResponse.model_validate(drug)

    def delete(
        self,
        db: Session,
        drug_id: UUID,
        actor_user_id: UUID,
        actor_role: str,
        actor_clinic_id: Optional[UUID],
    ) -> None:
        drug = repository.get_drug_by_id(db, drug_id)
        if drug is None:
            raise NotFoundError(DRUG_NOT_FOUND)

        if drug.clinic_id is None and actor_role != ROLE_ADMIN:
            raise ForbiddenError(GLOBAL_DRUG_ADMIN_ONLY)

        if drug.clinic_id is not None and drug.clinic_id != actor_clinic_id:
            raise ForbiddenError("You can only delete drugs from your own clinic.")

        repository.delete_drug(db, drug)
        db.commit()
        write_audit_log(
            db,
            user_id=actor_user_id,
            action="drug.delete",
            resource_type="drug",
            resource_id=str(drug_id),
            detail=f"Soft-deleted drug '{drug.drug_name}' ({drug.generic_name} {drug.strength})",
        )


drug_service = DrugService()
