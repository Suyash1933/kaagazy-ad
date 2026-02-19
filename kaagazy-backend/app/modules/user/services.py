from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.user.models import User
from app.modules.user.schemas import OnboardingStatus, UserCreate, UserRole, UserUpdate


class UserService:
    def get_or_create_user(self, db: Session, user_id: UUID, email: str) -> User:
        """Get existing user or create a minimal one for onboarding."""
        user = db.query(User).filter(User.user_id == user_id).first()
        if user:
            return user

        # New users start at CLINIC_DETAILS_PENDING by default
        user = User(
            user_id=user_id,
            email=email,
            first_name="",
            last_name="",
            role=UserRole.DOCTOR,
            onboarding_status=OnboardingStatus.CLINIC_DETAILS_PENDING,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    def update_profile(self, db: Session, user: User, profile_in) -> User:
        for field, value in profile_in.dict(exclude_unset=True).items():
            setattr(user, field, value)

        db.commit()
        db.refresh(user)
        return user

    def update_onboarding_status(
        self, db: Session, user_id: UUID, status: OnboardingStatus
    ) -> User:
        user = db.query(User).filter(User.user_id == user_id).first()
        if not user:
            raise ValueError(f"User {user_id} not found")

        user.onboarding_status = status
        db.commit()
        db.refresh(user)
        return user

    def get_user(self, db: Session, user_id: UUID) -> User | None:
        return db.query(User).filter(User.user_id == user_id).first()


user_service = UserService()
