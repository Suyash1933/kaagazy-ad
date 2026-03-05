from uuid import UUID

from sqlalchemy.exc import IntegrityError
from app.core.domain_errors import ConflictError, NotFoundError
from sqlalchemy.orm import Session

from app.modules.clinic.models import Clinic
from app.modules.clinic.repository import clinic_repo
from app.modules.clinic.schemas import ClinicCreate, ClinicDocumentUrls, ClinicUpdate
from app.modules.user.models import User
from app.modules.user.schemas import OnboardingStatus


class ClinicService:
    def resolve_onboarding_status(self, db: Session, user) -> OnboardingStatus:
        """Derive onboarding status from the user's linked clinic record."""
        if user.clinic_id is None:
            return OnboardingStatus.CLINIC_DETAILS_PENDING
        # Use user.clinic_id directly — avoids a redundant user re-fetch inside get_clinic_by_user.
        clinic = db.query(Clinic).filter(Clinic.clinic_id == user.clinic_id).first()
        return clinic.onboarding_status if clinic else OnboardingStatus.CLINIC_DETAILS_PENDING

    def get_clinic_by_user(self, db: Session, user_id: UUID) -> Clinic | None:
        """Return the clinic linked to this user, or None if they don't have one."""
        return clinic_repo.get_by_user_id(db, user_id)

    def create_clinic(
        self, db: Session, clinic_in: ClinicCreate, created_by: UUID
    ) -> Clinic:
        """
        Create a new clinic and associate with the creator user.
        Initial onboarding_status is DOCUMENTS_PENDING (clinic details step is done).
        Raises 409 if the user already owns a clinic.
        """
        if self.get_clinic_by_user(db, created_by):
            raise ConflictError("You have already created a clinic. Use PATCH /onboarding/clinic to update it.")

        clinic = Clinic(
            **clinic_in.model_dump(exclude_none=True),
            created_by=created_by,
            onboarding_status=OnboardingStatus.DOCUMENTS_PENDING,
        )
        try:
            db.add(clinic)
            db.flush()  # populate clinic_id before updating the user row

            user = db.query(User).filter(User.user_id == created_by).first()
            if user:
                user.clinic_id = clinic.clinic_id
                db.add(user)

            db.commit()
            db.refresh(clinic)
        except IntegrityError:
            db.rollback()
            raise ConflictError("A clinic already exists for this account.")
        return clinic

    def update_clinic(
        self, db: Session, clinic_in: ClinicUpdate, user_id: UUID
    ) -> Clinic:
        """Update the clinic details that belong to this user."""
        clinic = self.get_clinic_by_user(db, user_id)
        if not clinic:
            raise NotFoundError("No clinic found for this user.")

        updates = clinic_in.model_dump(exclude_unset=True)
        if not updates:
            return clinic  # nothing to do — skip the pointless commit

        for field, value in updates.items():
            setattr(clinic, field, value)

        clinic_repo.update(db, clinic)
        return clinic

    def update_onboarding_status(
        self, db: Session, clinic_id: UUID, status: OnboardingStatus
    ) -> Clinic:
        """Advance the clinic's onboarding status."""
        clinic = clinic_repo.get_by_id(db, clinic_id)
        if not clinic:
            raise NotFoundError(f"Clinic {clinic_id} not found.")

        clinic.onboarding_status = status
        clinic_repo.update(db, clinic)
        return clinic

    def save_document_urls(
        self, db: Session, clinic_id: UUID, urls: ClinicDocumentUrls
    ) -> Clinic:
        """
        Persist S3 document URLs on the clinic record.
        Only updates fields that are provided (non-None).
        """
        clinic = clinic_repo.get_by_id(db, clinic_id)
        if not clinic:
            raise NotFoundError(f"Clinic {clinic_id} not found.")

        for field, value in urls.model_dump(exclude_none=True).items():
            setattr(clinic, field, value)

        clinic_repo.update(db, clinic)
        return clinic


clinic_service = ClinicService()
