from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, Column, DateTime, Enum as SAEnum, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.core.db import Base
from app.modules.user.schemas import OnboardingStatus, UserRole


class User(Base):
    __tablename__ = "users"

    user_id = Column(PG_UUID(as_uuid=True), primary_key=True, index=True)
    clinic_id = Column(
        PG_UUID(as_uuid=True), ForeignKey("clinics.clinic_id"), nullable=True
    )

    email = Column(String, unique=True, index=True, nullable=False)
    phone = Column(String, nullable=True)

    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    role = Column(SAEnum(UserRole, name="user_role"), nullable=False)

    onboarding_status = Column(
        SAEnum(OnboardingStatus, name="onboarding_status_enum"),
        nullable=False,
        default=OnboardingStatus.CLINIC_DETAILS_PENDING,
    )

    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)

    last_login = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
