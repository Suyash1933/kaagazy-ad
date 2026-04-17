import logging
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.audit import write_audit_log
from app.modules.user.models import User
from app.modules.user.repository import user_repo
from app.modules.user.schemas import UserRole

logger = logging.getLogger(__name__)


class UserService:
    def get_or_create_user(
        self,
        db: Session,
        user_id: UUID,
        email: str,
        role: str = "",
        first_name: str = "",
        last_name: str = "",
    ) -> User:
        """Get existing user or create a minimal one for onboarding.

        If first_name/last_name are provided (from the Cognito ID token), they
        take priority over any email-derived placeholder stored in the DB.
        """
        user = user_repo.get_by_id(db, user_id)
        if not user and email:
            user = db.query(User).filter(User.email == email).first()
        if user:
            if not user.email and email:
                user.email = email
            # Overwrite stale placeholder with real Cognito-provided name.
            if first_name and user.first_name != first_name:
                user.first_name = first_name
                user.last_name = last_name
            user_repo.update(db, user)
            return user

        role_map = {
            "Admin": UserRole.ADMIN,
            "Doctor": UserRole.DOCTOR,
            "Receptionist": UserRole.RECEPTIONIST,
        }
        user_role = role_map.get(role, UserRole.DOCTOR)

        # Use Cognito-provided name when available; fall back to email local-part.
        if not first_name:
            local = email.split("@")[0] if email else ""
            parts = local.replace(".", " ").replace("_", " ").replace("-", " ").split()
            first_name = parts[0].capitalize() if parts else "User"
            last_name = " ".join(p.capitalize() for p in parts[1:]) if len(parts) > 1 else ""

        user = User(
            user_id=user_id,
            email=email,
            first_name=first_name,
            last_name=last_name,
            role=user_role,
        )
        user_repo.save(db, user)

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

        user_repo.update(db, user)
        return user

    def update_role(self, db: Session, user_id: UUID, role: UserRole) -> User | None:
        user = db.query(User).filter(User.user_id == user_id).first()
        if user and user.role != role:
            user.role = role
            db.commit()
            db.refresh(user)
        return user

    def get_user(self, db: Session, user_id: UUID) -> User | None:
        return user_repo.get_by_id(db, user_id)


user_service = UserService()
