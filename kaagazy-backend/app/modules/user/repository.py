"""User repository — all database access for the User model lives here."""

from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.user.models import User


class UserRepository:
    def get_by_id(self, db: Session, user_id: UUID) -> User | None:
        return db.query(User).filter(User.user_id == user_id).first()

    def get_by_email(self, db: Session, email: str) -> User | None:
        return db.query(User).filter(User.email == email).first()

    def save(self, db: Session, user: User) -> User:
        """Persist a new or modified User and return the refreshed instance."""
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    def update(self, db: Session, user: User) -> User:
        """Commit in-place changes to an already-tracked User instance."""
        db.commit()
        db.refresh(user)
        return user


user_repo = UserRepository()
