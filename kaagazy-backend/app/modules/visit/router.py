"""Visit API router.

PR-1: Router skeleton registered in main.py.
PR-2: POST   /visits
PR-3: PATCH  /visits/{visit_id}
PR-4: POST   /visits/{visit_id}/finalize
PR-5: GET    /patients/{patient_id}/visits
PR-6: GET    /visits/{visit_id}/summary

All endpoints require a valid Cognito JWT (or mock in dev).
Role enforcement for finalization is performed inside the service layer.
"""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user
from app.core.db import get_db
from app.core.responses import BaseAPIResponse
from app.modules.visit.schemas import (
    SoapPatchUpdate,
    VisitHistoryResponse,
    VisitResponse,
    VisitSummaryResponse,
    VisitWithVitalsCreate,
    VisitWithVitalsResponse,
)
from app.modules.visit.service import visit_service

router = APIRouter()


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ── PR-2: Create visit ────────────────────────────────────────────────────────


@router.post(
    "/visits",
    response_model=BaseAPIResponse[VisitWithVitalsResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new visit (always Draft)",
)
def create_visit(
    data: VisitWithVitalsCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[VisitWithVitalsResponse]:
    result = visit_service.create_visit(
        db=db, data=data, created_by=current_user.user_id
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


# ── PR-3: SOAP partial update ─────────────────────────────────────────────────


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
    result = visit_service.patch_soap(
        db=db, visit_id=visit_id, data=data, updated_by=current_user.user_id
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


# ── PR-4: Finalization ────────────────────────────────────────────────────────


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
    result = visit_service.finalize_visit(
        db=db,
        visit_id=visit_id,
        user_id=current_user.user_id,
        user_role=current_user.role,
        user_email=current_user.email,
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


# ── PR-5: Patient visit history ───────────────────────────────────────────────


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
    result = visit_service.get_patient_visits(
        db=db, patient_id=patient_id, page=page, page_size=page_size,
        user_id=current_user.user_id,
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


# ── PR-6: Visit summary ───────────────────────────────────────────────────────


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
    result = visit_service.get_visit_summary(
        db=db, visit_id=visit_id, user_id=current_user.user_id
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())
