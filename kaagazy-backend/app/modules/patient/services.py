from __future__ import annotations

import logging
from typing import Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import case, func, literal, or_, text
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import IntegrityError

logger = logging.getLogger(__name__)

from app.modules.patient.models import (
    Allergy,
    EmergencyContact,
    Insurance,
    MedicalProfile,
    Patient,
    PatientAddress,
    PatientContact,
    PatientMedia,
    PatientPreferences,
)
from app.modules.patient.schemas import (
    AllergyCreate,
    AllergyUpdate,
    EmergencyContactCreate,
    EmergencyContactUpdate,
    InsuranceCreate,
    InsuranceUpdate,
    MedicalProfileCreate,
    MedicalProfileUpdate,
    PatientAddressCreate,
    PatientAddressUpdate,
    PatientContactCreate,
    PatientContactUpdate,
    PatientCreate,
    PatientFullCreate,
    PatientFullUpdate,
    PatientMediaCreate,
    PatientMediaUpdate,
    PatientPatchUpdate,
    PatientPreferencesCreate,
    PatientPreferencesUpdate,
    PatientUpdate,
)


# ── Helper ──────────────────────────────────────────────────────────────────────


def _get_patient_or_404(db: Session, patient_id: UUID) -> Patient:
    patient = db.query(Patient).filter(Patient.patient_id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found"
        )
    return patient


# ══════════════════════════════════════════════════════════════════════════════
# 1. Patient (core)
# ══════════════════════════════════════════════════════════════════════════════


class PatientService:
    def create_patient(
        self, db: Session, patient_in: PatientCreate, created_by: UUID
    ) -> Patient:
        db_patient = Patient(**patient_in.model_dump(), created_by=created_by)
        db.add(db_patient)
        db.commit()
        db.refresh(db_patient)
        return db_patient

    def get_patient(self, db: Session, patient_id: UUID) -> Patient:
        return _get_patient_or_404(db, patient_id)

    def get_patients(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 50,
        clinic_id: Optional[UUID] = None,
    ) -> list[Patient]:
        query = db.query(Patient).filter(Patient.is_active)
        if clinic_id:
            query = query.filter(Patient.clinic_id == clinic_id)
        return query.offset(skip).limit(limit).all()

    def update_patient(
        self, db: Session, patient_id: UUID, patient_in: PatientUpdate
    ) -> Patient:
        db_patient = _get_patient_or_404(db, patient_id)
        for field, value in patient_in.model_dump(exclude_unset=True).items():
            setattr(db_patient, field, value)
        db.commit()
        db.refresh(db_patient)
        return db_patient

    def delete_patient(self, db: Session, patient_id: UUID) -> Patient:
        db_patient = _get_patient_or_404(db, patient_id)
        db_patient.is_active = False
        db.commit()
        db.refresh(db_patient)
        logger.info("Patient soft-deleted", extra={"patient_id": str(patient_id)})
        return db_patient

    # ── Flat API methods ──────────────────────────────────────────────────────

    def create_patient_full(
        self, db: Session, data: PatientFullCreate, created_by: UUID
    ) -> Patient:
        try:
            core_fields = data.model_dump(
                exclude={
                    "contact",
                    "address",
                    "emergency_contacts",
                    "allergies",
                    "insurance",
                    "medical_profile",
                    "preferences",
                    "media",
                }
            )
            db_patient = Patient(**core_fields, created_by=created_by)
            db.add(db_patient)
            db.flush()

            # Atomically assign per-clinic patient_no.
            row = db.execute(
                text("""
                    INSERT INTO clinic_patient_counters (clinic_id, last_no)
                    VALUES (:cid, 1)
                    ON CONFLICT (clinic_id) DO UPDATE
                        SET last_no = clinic_patient_counters.last_no + 1
                    RETURNING last_no
                """),
                {"cid": str(db_patient.clinic_id)},
            ).fetchone()
            db_patient.patient_no = row[0]
            db.flush()

            pid = db_patient.patient_id

            # Create contact and address only if provided (required fields)
            if data.contact is not None:
                patient_contact_service.upsert(db, pid, data.contact)
            if data.address is not None:
                patient_address_service.upsert(db, pid, data.address)
            if data.emergency_contacts is not None:
                for ec in data.emergency_contacts:
                    emergency_contact_service.create(db, pid, ec)
            if data.allergies is not None:
                for allergy in data.allergies:
                    allergy_service.create(db, pid, allergy)

            # Insurance has required fields (provider, policy_number) —
            # only create when explicitly provided
            if data.insurance is not None:
                insurance_service.upsert(db, pid, data.insurance)

            # Always initialize these tables (all fields are nullable)
            medical_profile_service.upsert(
                db,
                pid,
                data.medical_profile
                if data.medical_profile is not None
                else MedicalProfileCreate(),
            )
            patient_preferences_service.upsert(
                db,
                pid,
                data.preferences
                if data.preferences is not None
                else PatientPreferencesCreate(),
            )
            patient_media_service.upsert(
                db, pid, data.media if data.media is not None else PatientMediaCreate()
            )

            db.commit()
            logger.info(
                "Patient created",
                extra={
                    "patient_id": str(pid),
                    "clinic_id": str(core_fields.get("clinic_id", "")),
                },
            )
            return self.get_patient_full(db, pid)

        except IntegrityError as e:
            db.rollback()
            error_msg = str(e.orig)
            logger.warning(
                "Patient creation failed: integrity error",
                extra={"error": error_msg},
            )

            # Check for duplicate Aadhar number
            if "patient_contacts_aadhar_number_key" in error_msg:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="A patient with this Aadhar number already exists",
                )

            # Generic integrity error
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Database constraint violation: {error_msg}",
            )
        except Exception as e:
            db.rollback()
            raise

    def get_patient_full(self, db: Session, patient_id: UUID) -> Patient:
        patient = (
            db.query(Patient)
            .options(
                joinedload(Patient.contact),
                joinedload(Patient.address),
                joinedload(Patient.emergency_contacts),
                joinedload(Patient.allergies),
                joinedload(Patient.insurance),
                joinedload(Patient.medical_profile),
                joinedload(Patient.preferences),
                joinedload(Patient.media),
            )
            .filter(Patient.patient_id == patient_id)
            .first()
        )
        if not patient:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found"
            )
        return patient

    def update_patient_full(
        self, db: Session, patient_id: UUID, data: PatientFullUpdate
    ) -> Patient:
        db_patient = _get_patient_or_404(db, patient_id)

        core_updates = data.model_dump(
            exclude={
                "contact",
                "address",
                "emergency_contacts",
                "allergies",
                "insurance",
                "medical_profile",
                "preferences",
                "media",
            },
            exclude_unset=True,
        )
        for field, value in core_updates.items():
            setattr(db_patient, field, value)

        pid = db_patient.patient_id

        if data.contact is not None:
            patient_contact_service.upsert(db, pid, data.contact)
        if data.address is not None:
            patient_address_service.upsert(db, pid, data.address)
        if data.emergency_contacts is not None:
            # Replace-all strategy: delete existing, insert new
            db.query(EmergencyContact).filter(
                EmergencyContact.patient_id == pid
            ).delete()
            for ec in data.emergency_contacts:
                emergency_contact_service.create(db, pid, ec)
        if data.allergies is not None:
            db.query(Allergy).filter(Allergy.patient_id == pid).delete()
            for allergy in data.allergies:
                allergy_service.create(db, pid, allergy)
        if data.insurance is not None:
            insurance_service.upsert(db, pid, data.insurance)
        if data.medical_profile is not None:
            medical_profile_service.upsert(db, pid, data.medical_profile)
        if data.preferences is not None:
            patient_preferences_service.upsert(db, pid, data.preferences)
        if data.media is not None:
            patient_media_service.upsert(db, pid, data.media)

        db.commit()
        return self.get_patient_full(db, pid)

    def update_patient_by_tables(
        self, db: Session, patient_id: UUID, data: "PatientPatchUpdate"
    ) -> Patient:
        """
        Table-based PATCH update for normalized database structure.
        Only updates fields that are provided in the request.
        Uses transaction to ensure atomicity.
        """
        from app.modules.patient.schemas import PatientPatchUpdate
        from datetime import datetime

        db_patient = _get_patient_or_404(db, patient_id)
        pid = db_patient.patient_id

        updated_tables = []
        try:
            # Update patients table
            if data.patients is not None:
                updates = data.patients.model_dump(exclude_unset=True)
                for field, value in updates.items():
                    setattr(db_patient, field, value)
                db_patient.updated_at = datetime.now()
                updated_tables.append("patients")

            # Update or create patient_contacts
            if data.patient_contacts is not None:
                patient_contact_service.upsert(db, pid, data.patient_contacts)
                updated_tables.append("patient_contacts")

            # Update or create patient_addresses
            if data.patient_addresses is not None:
                patient_address_service.upsert(db, pid, data.patient_addresses)
                updated_tables.append("patient_addresses")

            # Update or create insurance
            if data.insurance is not None:
                insurance_service.upsert(db, pid, data.insurance)
                updated_tables.append("insurance")

            # Update or create medical_profiles
            if data.medical_profiles is not None:
                medical_profile_service.upsert(db, pid, data.medical_profiles)
                updated_tables.append("medical_profiles")

            # Update or create patient_preferences
            if data.patient_preferences is not None:
                patient_preferences_service.upsert(db, pid, data.patient_preferences)
                updated_tables.append("patient_preferences")

            # Replace all emergency_contacts
            if data.emergency_contacts is not None:
                # Delete existing contacts
                db.query(EmergencyContact).filter(
                    EmergencyContact.patient_id == pid
                ).delete()
                # Insert new contacts
                for ec in data.emergency_contacts:
                    emergency_contact_service.create(db, pid, ec)
                updated_tables.append("emergency_contacts")

            # Replace all allergies
            if data.allergies is not None:
                db.query(Allergy).filter(Allergy.patient_id == pid).delete()
                for allergy in data.allergies:
                    allergy_service.create(db, pid, allergy)
                updated_tables.append("allergies")

            # Update or create patient_media
            if data.patient_media is not None:
                patient_media_service.upsert(db, pid, data.patient_media)
                updated_tables.append("patient_media")

            db.commit()
            logger.info(
                "Patient updated",
                extra={"patient_id": str(pid), "tables": updated_tables},
            )
            return self.get_patient_full(db, pid)

        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to update patient: {str(e)}",
            )


# ══════════════════════════════════════════════════════════════════════════════
# 2. Patient Contact (1:1)
# ══════════════════════════════════════════════════════════════════════════════


class PatientContactService:
    def upsert(
        self,
        db: Session,
        patient_id: UUID,
        data: PatientContactCreate | PatientContactUpdate,
    ) -> PatientContact:
        _get_patient_or_404(db, patient_id)
        existing = (
            db.query(PatientContact)
            .filter(PatientContact.patient_id == patient_id)
            .first()
        )
        if existing:
            # Only update fields that are provided (exclude_unset=True)
            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(existing, field, value)
            db.commit()
            db.refresh(existing)
            return existing
        record = PatientContact(
            **data.model_dump(exclude_unset=True), patient_id=patient_id
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def get(self, db: Session, patient_id: UUID) -> PatientContact:
        _get_patient_or_404(db, patient_id)
        record = (
            db.query(PatientContact)
            .filter(PatientContact.patient_id == patient_id)
            .first()
        )
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Patient contact not found",
            )
        return record

    def update(
        self, db: Session, patient_id: UUID, data: PatientContactUpdate
    ) -> PatientContact:
        record = self.get(db, patient_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(record, field, value)
        db.commit()
        db.refresh(record)
        return record


# ══════════════════════════════════════════════════════════════════════════════
# 3. Patient Address (1:1)
# ══════════════════════════════════════════════════════════════════════════════


class PatientAddressService:
    def upsert(
        self,
        db: Session,
        patient_id: UUID,
        data: PatientAddressCreate | PatientAddressUpdate,
    ) -> PatientAddress:
        _get_patient_or_404(db, patient_id)
        existing = (
            db.query(PatientAddress)
            .filter(PatientAddress.patient_id == patient_id)
            .first()
        )
        if existing:
            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(existing, field, value)
            db.commit()
            db.refresh(existing)
            return existing
        record = PatientAddress(
            **data.model_dump(exclude_unset=True), patient_id=patient_id
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def get(self, db: Session, patient_id: UUID) -> PatientAddress:
        _get_patient_or_404(db, patient_id)
        record = (
            db.query(PatientAddress)
            .filter(PatientAddress.patient_id == patient_id)
            .first()
        )
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Patient address not found",
            )
        return record

    def update(
        self, db: Session, patient_id: UUID, data: PatientAddressUpdate
    ) -> PatientAddress:
        record = self.get(db, patient_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(record, field, value)
        db.commit()
        db.refresh(record)
        return record


# ══════════════════════════════════════════════════════════════════════════════
# 4. Emergency Contact (1:many)
# ══════════════════════════════════════════════════════════════════════════════


class EmergencyContactService:
    def create(
        self, db: Session, patient_id: UUID, data: EmergencyContactCreate
    ) -> EmergencyContact:
        _get_patient_or_404(db, patient_id)
        dump = data.model_dump()
        dump["relationship_"] = dump.pop("relationship", None)
        record = EmergencyContact(**dump, patient_id=patient_id)
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def list(self, db: Session, patient_id: UUID) -> list[EmergencyContact]:
        _get_patient_or_404(db, patient_id)
        return (
            db.query(EmergencyContact)
            .filter(EmergencyContact.patient_id == patient_id)
            .all()
        )

    def get(self, db: Session, patient_id: UUID, ec_id: UUID) -> EmergencyContact:
        _get_patient_or_404(db, patient_id)
        record = (
            db.query(EmergencyContact)
            .filter(
                EmergencyContact.emergency_contact_id == ec_id,
                EmergencyContact.patient_id == patient_id,
            )
            .first()
        )
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Emergency contact not found",
            )
        return record

    def update(
        self, db: Session, patient_id: UUID, ec_id: UUID, data: EmergencyContactUpdate
    ) -> EmergencyContact:
        record = self.get(db, patient_id, ec_id)
        dump = data.model_dump(exclude_unset=True)
        if "relationship" in dump:
            dump["relationship_"] = dump.pop("relationship")
        for field, value in dump.items():
            setattr(record, field, value)
        db.commit()
        db.refresh(record)
        return record

    def delete(self, db: Session, patient_id: UUID, ec_id: UUID) -> None:
        record = self.get(db, patient_id, ec_id)
        db.delete(record)
        db.commit()


# ══════════════════════════════════════════════════════════════════════════════
# 5. Allergy (1:many)
# ══════════════════════════════════════════════════════════════════════════════

_SEVERITY_ORDER = case(
    (Allergy.severity == "Life-Threatening", 0),
    (Allergy.severity == "Severe", 1),
    (Allergy.severity == "Moderate", 2),
    (Allergy.severity == "Mild", 3),
    else_=99,
)


class AllergyService:
    def create(
        self,
        db: Session,
        patient_id: UUID,
        data: AllergyCreate,
        created_by: UUID | None = None,
    ) -> Allergy:
        _get_patient_or_404(db, patient_id)
        record = Allergy(
            **data.model_dump(), patient_id=patient_id, created_by=created_by
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def list(self, db: Session, patient_id: UUID) -> list[Allergy]:
        _get_patient_or_404(db, patient_id)
        return (
            db.query(Allergy)
            .filter(Allergy.patient_id == patient_id)
            .order_by(_SEVERITY_ORDER)
            .all()
        )

    def get(self, db: Session, patient_id: UUID, allergy_id: UUID) -> Allergy:
        _get_patient_or_404(db, patient_id)
        record = (
            db.query(Allergy)
            .filter(
                Allergy.allergy_id == allergy_id,
                Allergy.patient_id == patient_id,
            )
            .first()
        )
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Allergy not found",
            )
        return record

    def update(
        self, db: Session, patient_id: UUID, allergy_id: UUID, data: AllergyUpdate
    ) -> Allergy:
        record = self.get(db, patient_id, allergy_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(record, field, value)
        db.commit()
        db.refresh(record)
        return record

    def delete(self, db: Session, patient_id: UUID, allergy_id: UUID) -> None:
        record = self.get(db, patient_id, allergy_id)
        db.delete(record)
        db.commit()

    def check_drug_allergy(
        self, db: Session, patient_id: UUID, drug_name: str
    ) -> list[Allergy]:
        _get_patient_or_404(db, patient_id)
        return (
            db.query(Allergy)
            .filter(
                Allergy.patient_id == patient_id,
                # Only match drug-type or unclassified allergies; skip Food/Environmental/Contact
                or_(Allergy.reaction_type.is_(None), Allergy.reaction_type == "Drug"),
                or_(
                    # allergen name contains the drug name (e.g. "Amoxicillin-Clavulanate" ∋ "Amoxicillin")
                    Allergy.allergen.ilike(f"%{drug_name}%"),
                    # drug name contains the allergen name (e.g. "Penicillin G" ∋ "Penicillin")
                    literal(drug_name.lower()).like(
                        func.concat("%", func.lower(Allergy.allergen), "%")
                    ),
                ),
            )
            .order_by(_SEVERITY_ORDER)
            .all()
        )


# ══════════════════════════════════════════════════════════════════════════════
# 6. Insurance (1:1)
# ══════════════════════════════════════════════════════════════════════════════


class InsuranceService:
    def upsert(
        self, db: Session, patient_id: UUID, data: InsuranceCreate | InsuranceUpdate
    ) -> Insurance:
        _get_patient_or_404(db, patient_id)
        existing = (
            db.query(Insurance).filter(Insurance.patient_id == patient_id).first()
        )
        if existing:
            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(existing, field, value)
            db.commit()
            db.refresh(existing)
            return existing
        record = Insurance(**data.model_dump(exclude_unset=True), patient_id=patient_id)
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def get(self, db: Session, patient_id: UUID) -> Insurance:
        _get_patient_or_404(db, patient_id)
        record = db.query(Insurance).filter(Insurance.patient_id == patient_id).first()
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Insurance record not found",
            )
        return record

    def update(self, db: Session, patient_id: UUID, data: InsuranceUpdate) -> Insurance:
        record = self.get(db, patient_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(record, field, value)
        db.commit()
        db.refresh(record)
        return record

    def delete(self, db: Session, patient_id: UUID) -> None:
        record = self.get(db, patient_id)
        db.delete(record)
        db.commit()


# ══════════════════════════════════════════════════════════════════════════════
# 6. Medical Profile (1:1)
# ══════════════════════════════════════════════════════════════════════════════


class MedicalProfileService:
    def upsert(
        self,
        db: Session,
        patient_id: UUID,
        data: MedicalProfileCreate | MedicalProfileUpdate,
    ) -> MedicalProfile:
        _get_patient_or_404(db, patient_id)
        existing = (
            db.query(MedicalProfile)
            .filter(MedicalProfile.patient_id == patient_id)
            .first()
        )
        if existing:
            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(existing, field, value)
            db.commit()
            db.refresh(existing)
            return existing
        record = MedicalProfile(
            **data.model_dump(exclude_unset=True), patient_id=patient_id
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def get(self, db: Session, patient_id: UUID) -> MedicalProfile:
        _get_patient_or_404(db, patient_id)
        record = (
            db.query(MedicalProfile)
            .filter(MedicalProfile.patient_id == patient_id)
            .first()
        )
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medical profile not found",
            )
        return record

    def update(
        self, db: Session, patient_id: UUID, data: MedicalProfileUpdate
    ) -> MedicalProfile:
        record = self.get(db, patient_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(record, field, value)
        db.commit()
        db.refresh(record)
        return record


# ══════════════════════════════════════════════════════════════════════════════
# 7. Patient Preferences (1:1)
# ══════════════════════════════════════════════════════════════════════════════


class PatientPreferencesService:
    def upsert(
        self,
        db: Session,
        patient_id: UUID,
        data: PatientPreferencesCreate | PatientPreferencesUpdate,
    ) -> PatientPreferences:
        _get_patient_or_404(db, patient_id)
        existing = (
            db.query(PatientPreferences)
            .filter(PatientPreferences.patient_id == patient_id)
            .first()
        )
        if existing:
            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(existing, field, value)
            db.commit()
            db.refresh(existing)
            return existing
        record = PatientPreferences(
            **data.model_dump(exclude_unset=True), patient_id=patient_id
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def get(self, db: Session, patient_id: UUID) -> PatientPreferences:
        _get_patient_or_404(db, patient_id)
        record = (
            db.query(PatientPreferences)
            .filter(PatientPreferences.patient_id == patient_id)
            .first()
        )
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Patient preferences not found",
            )
        return record

    def update(
        self, db: Session, patient_id: UUID, data: PatientPreferencesUpdate
    ) -> PatientPreferences:
        record = self.get(db, patient_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(record, field, value)
        db.commit()
        db.refresh(record)
        return record


# ══════════════════════════════════════════════════════════════════════════════
# 8. Patient Media (1:1)
# ══════════════════════════════════════════════════════════════════════════════


class PatientMediaService:
    def upsert(
        self,
        db: Session,
        patient_id: UUID,
        data: PatientMediaCreate | PatientMediaUpdate,
    ) -> PatientMedia:
        _get_patient_or_404(db, patient_id)
        existing = (
            db.query(PatientMedia).filter(PatientMedia.patient_id == patient_id).first()
        )
        if existing:
            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(existing, field, value)
            db.commit()
            db.refresh(existing)
            return existing
        record = PatientMedia(
            **data.model_dump(exclude_unset=True), patient_id=patient_id
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def get(self, db: Session, patient_id: UUID) -> PatientMedia:
        _get_patient_or_404(db, patient_id)
        record = (
            db.query(PatientMedia).filter(PatientMedia.patient_id == patient_id).first()
        )
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Patient media not found",
            )
        return record

    def delete(self, db: Session, patient_id: UUID) -> None:
        record = self.get(db, patient_id)
        db.delete(record)
        db.commit()


# ── Singleton instances ─────────────────────────────────────────────────────────

patient_service = PatientService()
patient_contact_service = PatientContactService()
patient_address_service = PatientAddressService()
emergency_contact_service = EmergencyContactService()
allergy_service = AllergyService()
insurance_service = InsuranceService()
medical_profile_service = MedicalProfileService()
patient_preferences_service = PatientPreferencesService()
patient_media_service = PatientMediaService()
