"""Drug Master API router."""

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, get_current_user
from app.core.db import get_db
from app.core.responses import BaseAPIResponse
from app.modules.drug.schemas import DrugCreate, DrugResponse, DrugSearchResult, DrugUpdate
from app.modules.drug.service import drug_service

router = APIRouter()


def _now() -> datetime:
    return datetime.now(timezone.utc)


@router.get(
    "/drugs",
    response_model=BaseAPIResponse[list[DrugSearchResult]],
    summary="Fuzzy autocomplete search over drug_name and generic_name",
)
def search_drugs(
    q: str = Query(
        default="",
        min_length=3,
        max_length=100,
        description="Search term — 3–100 characters (brand or generic name)",
    ),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[list[DrugSearchResult]]:
    results = drug_service.search(db, q=q, clinic_id=current_user.clinic_id)
    return BaseAPIResponse(success=True, data=results, timestamp=_now())


@router.post(
    "/drugs",
    response_model=BaseAPIResponse[DrugResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new drug. Leave clinic_id null for a global drug (Admin only).",
)
def create_drug(
    data: DrugCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[DrugResponse]:
    result = drug_service.create(
        db,
        data=data,
        actor_user_id=current_user.user_id,
        actor_role=current_user.role,
        actor_clinic_id=current_user.clinic_id,
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


@router.get(
    "/drugs/{drug_id}",
    response_model=BaseAPIResponse[DrugResponse],
    summary="Get a single drug by ID",
)
def get_drug(
    drug_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[DrugResponse]:
    result = drug_service.get(db, drug_id=drug_id)
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


@router.put(
    "/drugs/{drug_id}",
    response_model=BaseAPIResponse[DrugResponse],
    summary="Update a drug (Admin for global drugs; clinic Admin for clinic drugs)",
)
def update_drug(
    drug_id: UUID,
    data: DrugUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[DrugResponse]:
    result = drug_service.update(
        db,
        drug_id=drug_id,
        data=data,
        actor_user_id=current_user.user_id,
        actor_role=current_user.role,
        actor_clinic_id=current_user.clinic_id,
    )
    return BaseAPIResponse(success=True, data=result, timestamp=_now())


@router.delete(
    "/drugs/{drug_id}",
    response_model=BaseAPIResponse[None],
    summary="Soft-delete a drug (is_active → false)",
)
def delete_drug(
    drug_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseAPIResponse[None]:
    drug_service.delete(
        db,
        drug_id=drug_id,
        actor_user_id=current_user.user_id,
        actor_role=current_user.role,
        actor_clinic_id=current_user.clinic_id,
    )
    return BaseAPIResponse(success=True, data=None, timestamp=_now())
