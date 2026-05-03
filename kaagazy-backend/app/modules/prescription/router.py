"""Prescription API router."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, get_current_user
from app.core.db import get_db
from app.core.responses import BaseAPIResponse
from app.modules.prescription.schemas import PrescriptionCreate, PrescriptionObservationUpdate, PrescriptionResponse, PrescriptionUpdate
from app.modules.prescription.service import prescription_service

router = APIRouter()


def _now() -> datetime:
    return datetime.now(timezone.utc)


@router.post(
    "/visits/{visit_id}/prescriptions",
    response_model=BaseAPIResponse[PrescriptionResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a prescription with medications for a visit",
)
def create_prescription(
    visit_id: UUID,
    data: PrescriptionCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[PrescriptionResponse]:
    result = prescription_service.create_prescription(
        db=db, visit_id=visit_id, data=data, prescribed_by=current_user.user_id
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


@router.put(
    "/visits/{visit_id}/prescriptions/{prescription_id}",
    response_model=BaseAPIResponse[PrescriptionResponse],
    summary="Replace the medication list for a prescription (empty list = Discontinued)",
)
def update_prescription(
    visit_id: UUID,
    prescription_id: UUID,
    data: PrescriptionUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[PrescriptionResponse]:
    result = prescription_service.update_prescription(
        db=db,
        visit_id=visit_id,
        prescription_id=prescription_id,
        data=data,
        updated_by=current_user.user_id,
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


@router.patch(
    "/visits/{visit_id}/prescriptions/{prescription_id}/observation",
    response_model=BaseAPIResponse[PrescriptionResponse],
    summary="Update observation text on a prescription",
)
def patch_observation(
    visit_id: UUID,
    prescription_id: UUID,
    data: PrescriptionObservationUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[PrescriptionResponse]:
    result = prescription_service.patch_observation(
        db=db,
        visit_id=visit_id,
        prescription_id=prescription_id,
        data=data,
        updated_by=current_user.user_id,
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


@router.get(
    "/visits/{visit_id}/prescriptions",
    response_model=BaseAPIResponse[list[PrescriptionResponse]],
    summary="Get all prescriptions for a visit",
)
def get_visit_prescriptions(
    visit_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[list[PrescriptionResponse]]:
    result = prescription_service.get_prescriptions_for_visit(db=db, visit_id=visit_id)
    return BaseAPIResponse(success=True, data=result, timestamp=_now())
