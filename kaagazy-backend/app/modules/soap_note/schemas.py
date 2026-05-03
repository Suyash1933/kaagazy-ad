"""SoapNote Pydantic schemas."""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, computed_field

from app.core import doctor_id as _did
from app.core.config import settings


class SoapNoteUpsert(BaseModel):
    chief_complaint: Optional[str] = None
    hpi: Optional[str] = None
    ros: Optional[str] = None
    physical_exam: Optional[str] = None
    lab_results: Optional[str] = None
    primary_dx: Optional[str] = None
    differential_dx: Optional[str] = None
    clinical_impression: Optional[str] = None
    medications_text: Optional[str] = None
    procedures: Optional[str] = None
    follow_up: Optional[str] = None
    patient_education: Optional[str] = None
    referrals: Optional[str] = None


class SoapNoteResponse(BaseModel):
    soap_note_id: UUID
    visit_id: UUID
    chief_complaint: Optional[str] = None
    hpi: Optional[str] = None
    ros: Optional[str] = None
    physical_exam: Optional[str] = None
    lab_results: Optional[str] = None
    primary_dx: Optional[str] = None
    differential_dx: Optional[str] = None
    clinical_impression: Optional[str] = None
    medications_text: Optional[str] = None
    procedures: Optional[str] = None
    follow_up: Optional[str] = None
    patient_education: Optional[str] = None
    referrals: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    created_by: UUID

    model_config = ConfigDict(from_attributes=True)


class UserInfoResponse(BaseModel):
    user_id: UUID
    user_no: Optional[int] = None
    first_name: str
    last_name: str
    role: str

    @computed_field
    @property
    def display_id(self) -> str:
        if self.user_no is None:
            return "DOC-??????"
        return _did.encode(self.user_no, settings.DOCTOR_ID_SALT)

    model_config = ConfigDict(from_attributes=True)
