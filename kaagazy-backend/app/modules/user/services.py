import logging
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.audit import write_audit_log
from app.modules.user.models import User
from app.modules.user.schemas import UserRole

logger = logging.getLogger(__name__)


class UserService:
    def get_or_create_user(
        self, db: Session, user_id: UUID, email: str, role: str = ""
    ) -> User:
        """Get existing user or create a minimal one for onboarding."""
        user = db.query(User).filter(User.user_id == user_id).first()
        if user:
            return user

        role_map = {
            "Admin": UserRole.ADMIN,
            "Doctor": UserRole.DOCTOR,
            "Receptionist": UserRole.RECEPTIONIST,
        }
        user_role = role_map.get(role, UserRole.DOCTOR)

        user = User(
            user_id=user_id,
            email=email,
            first_name="",
            last_name="",
            role=user_role,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        logger.info("New user created via get_or_create_user: user_id=%s", user_id)
        write_audit_log(
            db,
            user_id,
            "user_created",
            resource_type="user",
            resource_id=str(user_id),
        )

        return user

    def update_profile(self, db: Session, user: User, profile_in) -> User:
        for field, value in profile_in.model_dump(exclude_unset=True).items():
            setattr(user, field, value)

        db.commit()
        db.refresh(user)
        return user

    def update_role(self, db: Session, user_id: UUID, role: UserRole) -> User | None:
        user = db.query(User).filter(User.user_id == user_id).first()
        if user and user.role != role:
            user.role = role
            db.commit()
            db.refresh(user)
        return user

    def get_user(self, db: Session, user_id: UUID) -> User | None:
        return db.query(User).filter(User.user_id == user_id).first()


user_service = UserService()
