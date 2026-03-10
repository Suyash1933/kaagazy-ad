from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Boolean, Column, DateTime, Enum as SAEnum, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.core.db import Base
from app.modules.user.schemas import OnboardingStatus


class Clinic(Base):
    __tablename__ = "clinics"

    clinic_id = Column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid4, index=True
    )

    # Core clinic details
    name = Column(String, nullable=False, index=True)
    location = Column(String, nullable=False)
    company_size = Column(String, nullable=True)
    website = Column(String, nullable=True)
    address = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    email = Column(String, nullable=True)
    license_number = Column(String, nullable=True)

    # Onboarding state — owned by the clinic, not the user
    onboarding_status = Column(
        SAEnum(
            OnboardingStatus,
            native_enum=False,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
        default=OnboardingStatus.DOCUMENTS_PENDING,
    )

    # Document S3 URLs — stored after upload, null until uploaded
    doc_aadhar_url = Column(String(500), nullable=True)
    doc_medical_registration_url = Column(String(500), nullable=True)
    doc_medical_degree_url = Column(String(500), nullable=True)
    doc_experience_url = Column(String(500), nullable=True)

    is_active = Column(Boolean, default=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # UUID of the admin user who created this clinic
    created_by = Column(PG_UUID(as_uuid=True), nullable=True)
