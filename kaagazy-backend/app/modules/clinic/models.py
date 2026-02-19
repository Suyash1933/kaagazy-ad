from datetime import datetime
from uuid import uuid4

from sqlalchemy import Boolean, Column, DateTime, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.core.db import Base


class Clinic(Base):
    __tablename__ = "clinics"

    clinic_id = Column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid4, index=True
    )
    name = Column(String, nullable=False, index=True)
    location = Column(String, nullable=False)
    company_size = Column(String, nullable=True)
    website = Column(String, nullable=True)

    address = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    email = Column(String, nullable=True)
    license_number = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    created_by = Column(
        PG_UUID(as_uuid=True), nullable=True
    )  # Using UUID directly to avoid circular dependency
