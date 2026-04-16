"""SoapNote ORM model — one-to-one with Visit."""
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Column, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship

from app.core.db import Base


class SoapNote(Base):
    __tablename__ = "soap_notes"

    soap_note_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    visit_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("visits.visit_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )

    # Subjective
    chief_complaint = Column(Text, nullable=True)
    hpi = Column(Text, nullable=True)
    ros = Column(Text, nullable=True)

    # Objective
    physical_exam = Column(Text, nullable=True)
    lab_results = Column(Text, nullable=True)

    # Assessment
    primary_dx = Column(Text, nullable=True)
    differential_dx = Column(Text, nullable=True)
    clinical_impression = Column(Text, nullable=True)

    # Plan
    medications_text = Column(Text, nullable=True)
    procedures = Column(Text, nullable=True)
    follow_up = Column(Text, nullable=True)
    patient_education = Column(Text, nullable=True)
    referrals = Column(Text, nullable=True)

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
    created_by = Column(PG_UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)

    visit = relationship("Visit", backref="soap_note", uselist=False)
