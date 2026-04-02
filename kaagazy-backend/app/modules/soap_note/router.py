"""SoapNote API router."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, get_current_user
from app.core.constants import ACCESS_DENIED_DETAIL
from app.core.db import get_db
from app.core.responses import BaseAPIResponse
from app.modules.patient.models import Patient
from app.modules.soap_note.schemas import (
    SoapNoteResponse,
    SoapNoteUpsert,
    UserInfoResponse,
)
from app.modules.soap_note.service import soap_note_service
from app.modules.user.models import User
from app.modules.visit.models import Visit

router = APIRouter()


def _require_visit_clinic(db: Session, visit_id: UUID, clinic_id: UUID | None) -> None:
    """Raise 403 if the visit's patient does not belong to the caller's clinic."""
    if clinic_id is None:
        return  # AUTH_ENABLED=False (dev/test)
    row = db.query(Visit.patient_id).filter(Visit.visit_id == visit_id).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Visit not found"
        )
    pat = (
        db.query(Patient.clinic_id).filter(Patient.patient_id == row.patient_id).first()
    )
    if pat is None or pat.clinic_id != clinic_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=ACCESS_DENIED_DETAIL
        )


def _now() -> datetime:
    return datetime.now(timezone.utc)


@router.put(
    "/visits/{visit_id}/soap-note",
    response_model=BaseAPIResponse[SoapNoteResponse],
    summary="Create or update SOAP note for a visit",
)
def upsert_soap_note(
    visit_id: UUID,
    data: SoapNoteUpsert,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[SoapNoteResponse]:
    _require_visit_clinic(db, visit_id, current_user.clinic_id)
    result = soap_note_service.upsert(
        db=db, visit_id=visit_id, data=data, user_id=current_user.user_id
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


@router.get(
    "/visits/{visit_id}/soap-note",
    response_model=BaseAPIResponse[SoapNoteResponse],
    summary="Get SOAP note for a visit",
)
def get_soap_note(
    visit_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[SoapNoteResponse]:
    _require_visit_clinic(db, visit_id, current_user.clinic_id)
    result = soap_note_service.get_for_visit(
        db=db, visit_id=visit_id, user_id=current_user.user_id
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


@router.get(
    "/users/{user_id}/info",
    response_model=BaseAPIResponse[UserInfoResponse],
    summary="Get basic user info (name + role)",
)
def get_user_info(
    user_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[UserInfoResponse]:
    user = db.query(User).filter(User.user_id == user_id).first()
    if user is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="User not found")
    return BaseAPIResponse(
        success=True,
        data=UserInfoResponse.model_validate(user),
        timestamp=_now(),
    )
