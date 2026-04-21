"""SoapNote API router."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, get_current_user
from app.core.constants import ACCESS_DENIED_DETAIL
from app.core.db import get_db
from app.core.responses import BaseAPIResponse
from app.modules.soap_note.schemas import (
    SoapNoteResponse,
    SoapNoteUpsert,
    UserInfoResponse,
)
from app.modules.soap_note.service import soap_note_service
from app.modules.user.repository import user_repo
from app.modules.visit.repository import get_patient_clinic_id, get_visit_by_id

router = APIRouter()


def _require_visit_clinic(db: Session, visit_id: UUID, clinic_id: UUID | None) -> None:
    """Raise 403 if the visit's patient does not belong to the caller's clinic."""
    if clinic_id is None:
        return  # AUTH_ENABLED=False (dev/test)
    visit = get_visit_by_id(db, visit_id)
    if visit is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Visit not found"
        )
    patient_clinic = get_patient_clinic_id(db, visit.patient_id)
    if patient_clinic is None or patient_clinic != clinic_id:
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
    user = user_repo.get_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    # Only allow access to users in the same clinic (or dev mode)
    if current_user.clinic_id is not None and user.clinic_id != current_user.clinic_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=ACCESS_DENIED_DETAIL
        )
    return BaseAPIResponse(
        success=True,
        data=UserInfoResponse.model_validate(user),
        timestamp=_now(),
    )
