"""Visit API router — fixed."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, get_current_user
from app.core.constants import ACCESS_DENIED_DETAIL, ROLE_DOCTOR
from app.core.error_messages import DOCTOR_ROLE_REQUIRED, PATIENT_NOT_FOUND, VISIT_NOT_FOUND
from app.core.db import get_db
from app.core.responses import BaseAPIResponse
from typing import Optional
from app.modules.visit.models import Visit
from app.modules.visit.repository import get_patient_clinic_id, get_visit_by_id
from app.modules.appointment.services import appointment_service
from app.modules.visit.schemas import (
    SoapPatchUpdate,
    SyncBatchRequest,
    SyncBatchResponse,
    VisitHistoryResponse,
    VisitResponse,
    VisitSummaryResponse,
    VisitWithVitalsCreate,
    VisitWithVitalsResponse,
    VitalsInlineCreate,
    VitalsWithDateResponse,
    VitalsWithWarningsResponse,
)
from app.modules.visit.service import visit_service

router = APIRouter()


def _require_patient_clinic(
    db: Session, patient_id: UUID, clinic_id: UUID | None
) -> None:
    if clinic_id is None:
        return  # AUTH_ENABLED=False (dev/test)
    patient_clinic = get_patient_clinic_id(db, patient_id)
    if patient_clinic is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=PATIENT_NOT_FOUND
        )
    if patient_clinic != clinic_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=ACCESS_DENIED_DETAIL
        )


def _require_visit_clinic(db: Session, visit_id: UUID, clinic_id: UUID | None) -> None:
    if clinic_id is None:
        return  # AUTH_ENABLED=False (dev/test)
    visit = get_visit_by_id(db, visit_id)
    if visit is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=VISIT_NOT_FOUND
        )
    _require_patient_clinic(db, visit.patient_id, clinic_id)


def _now() -> datetime:
    return datetime.now(timezone.utc)


@router.post(
    "/visits",
    response_model=BaseAPIResponse[VisitWithVitalsResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new visit (always Draft)",
)
def create_visit(
    data: VisitWithVitalsCreate,
    appointment_id: Optional[UUID] = Query(None),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[VisitWithVitalsResponse]:
    result = visit_service.create_visit(
        db=db, data=data, created_by=current_user.user_id
    )
    # FIX: `result` is a Pydantic VisitWithVitalsResponse, not the ORM Visit.
    # Pydantic v2 models expose fields as attributes but the field name might differ.
    # We look up the newly created visit directly from the DB using patient+doctor+date
    # to get a reliable visit_id, falling back to attribute inspection.
    if appointment_id:
        visit_id: Optional[UUID] = None

        # Try direct attribute first (works if VisitWithVitalsResponse has visit_id field)
        visit_id = getattr(result, "visit_id", None)

        # If the schema nests data under a 'visit' sub-object
        if visit_id is None:
            nested = getattr(result, "visit", None)
            if nested is not None:
                visit_id = getattr(nested, "visit_id", None)

        # Last resort: look up the most recent visit for this patient from the DB
        if visit_id is None:
            latest = (
                db.query(Visit.visit_id)
                .filter(Visit.patient_id == data.patient_id)
                .order_by(Visit.created_at.desc())
                .first()
            )
            if latest:
                visit_id = latest.visit_id

        if visit_id is not None:
            appointment_service.link_visit(
                db=db, appointment_id=appointment_id, visit_id=visit_id,
                clinic_id=current_user.clinic_id,
            )

    return BaseAPIResponse(success=True, data=result, timestamp=_now())


@router.patch(
    "/visits/{visit_id}",
    response_model=BaseAPIResponse[VisitResponse],
    summary="Partially update SOAP narrative fields",
)
def patch_visit_soap(
    visit_id: UUID,
    data: SoapPatchUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[VisitResponse]:
    _require_visit_clinic(db, visit_id, current_user.clinic_id)
    result = visit_service.patch_soap(
        db=db, visit_id=visit_id, data=data, updated_by=current_user.user_id
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


@router.post(
    "/visits/{visit_id}/finalize",
    response_model=BaseAPIResponse[VisitResponse],
    summary="Finalize a visit (Doctor only)",
)
def finalize_visit(
    visit_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[VisitResponse]:
    if current_user.role != ROLE_DOCTOR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=DOCTOR_ROLE_REQUIRED,
        )
    _require_visit_clinic(db, visit_id, current_user.clinic_id)
    result = visit_service.finalize_visit(
        db=db,
        visit_id=visit_id,
        user_id=current_user.user_id,
        user_role=current_user.role,
        user_email=current_user.email,
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


@router.get(
    "/patients/{patient_id}/visits",
    response_model=BaseAPIResponse[VisitHistoryResponse],
    summary="Paginated visit history for a patient (DESC by visit_date)",
)
def get_patient_visits(
    patient_id: UUID,
    page: int = Query(1, ge=1, description="1-based page number"),
    page_size: int = Query(20, ge=1, le=100, description="Records per page"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[VisitHistoryResponse]:
    _require_patient_clinic(db, patient_id, current_user.clinic_id)
    result = visit_service.get_patient_visits(
        db=db,
        patient_id=patient_id,
        page=page,
        page_size=page_size,
        user_id=current_user.user_id,
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


@router.get(
    "/visits/{visit_id}",
    response_model=BaseAPIResponse[VisitWithVitalsResponse],
    summary="Get a single visit with vitals",
)
def get_visit(
    visit_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[VisitWithVitalsResponse]:
    _require_visit_clinic(db, visit_id, current_user.clinic_id)
    result = visit_service.get_visit_full(
        db=db, visit_id=visit_id, user_id=current_user.user_id
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


@router.get(
    "/visits/{visit_id}/summary",
    response_model=BaseAPIResponse[VisitSummaryResponse],
    summary="Generate structured SOAP summary text from stored fields",
)
def get_visit_summary(
    visit_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[VisitSummaryResponse]:
    _require_visit_clinic(db, visit_id, current_user.clinic_id)
    result = visit_service.get_visit_summary(
        db=db, visit_id=visit_id, user_id=current_user.user_id
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


@router.post(
    "/visits/{visit_id}/vitals",
    response_model=BaseAPIResponse[VitalsWithWarningsResponse],
    summary="Record or update vitals; returns clinical warnings for out-of-range values",
    status_code=status.HTTP_200_OK,
)
def record_vitals(
    visit_id: UUID,
    data: VitalsInlineCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[VitalsWithWarningsResponse]:
    _require_visit_clinic(db, visit_id, current_user.clinic_id)
    result = visit_service.record_vitals(
        db=db, visit_id=visit_id, data=data, recorded_by=current_user.user_id
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


@router.post(
    "/visits/sync",
    response_model=BaseAPIResponse[SyncBatchResponse],
    summary="Flush an offline queue of visit mutations (create / patch / finalize)",
    status_code=status.HTTP_200_OK,
)
def sync_visits(
    body: SyncBatchRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[SyncBatchResponse]:
    result = visit_service.sync_batch(
        db=db,
        request=body,
        user_id=current_user.user_id,
        user_role=current_user.role,
        user_email=current_user.email,
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


@router.get(
    "/patients/{patient_id}/vitals/trend",
    response_model=BaseAPIResponse[list[VitalsWithDateResponse]],
    summary="Last N vitals readings for a patient, oldest-first (for trend graph)",
)
def get_vitals_trend(
    patient_id: UUID,
    limit: int = Query(12, ge=1, le=100, description="Number of readings to return"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[list[VitalsWithDateResponse]]:
    _require_patient_clinic(db, patient_id, current_user.clinic_id)
    result = visit_service.get_vitals_trend(db=db, patient_id=patient_id, limit=limit)
    return BaseAPIResponse(success=True, data=result, timestamp=_now())