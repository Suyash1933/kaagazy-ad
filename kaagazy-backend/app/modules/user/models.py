from datetime import datetime, timezone

from sqlalchemy import BigInteger, Boolean, Column, DateTime, Enum as SAEnum, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.core.db import Base
from app.modules.user.schemas import UserRole


class User(Base):
    __tablename__ = "users"

    user_id = Column(PG_UUID(as_uuid=True), primary_key=True, index=True)
    user_no = Column(BigInteger, nullable=True, unique=True)
    clinic_id = Column(
        PG_UUID(as_uuid=True), ForeignKey("clinics.clinic_id"), nullable=True
    )

    email = Column(String, unique=True, index=True, nullable=False)
    phone = Column(String, nullable=True)

    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    role = Column(
        SAEnum(
            UserRole, native_enum=False, values_callable=lambda e: [m.value for m in e]
        ),
        nullable=False,
    )

    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)

    last_login = Column(DateTime(timezone=True), nullable=True)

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
