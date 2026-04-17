from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, get_current_user
from app.core.constants import ALLERGY_DETAIL_ROUTE, ALLERGY_ROUTE, DRUG_CHECK_ROUTE
from app.core.db import get_db
from app.core.responses import BaseAPIResponse
from app.core.utils import utcnow
from app.modules.patient.schemas import (
    AllergyCreate,
    AllergyResponse,
    AllergyUpdate,
    DrugAllergyCheckRequest,
    DrugAllergyCheckResponse,
)
from app.modules.patient.services import allergy_service

router = APIRouter()


@router.post(
    ALLERGY_ROUTE,
    response_model=BaseAPIResponse[AllergyResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_allergy(
    patient_id: UUID,
    allergy_in: AllergyCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = allergy_service.create(db=db, patient_id=patient_id, data=allergy_in, created_by=current_user.user_id)
    return BaseAPIResponse(success=True, data=record, timestamp=utcnow())


@router.get(
    ALLERGY_ROUTE,
    response_model=BaseAPIResponse[list[AllergyResponse]],
)
def list_allergies(
    patient_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    records = allergy_service.list(db=db, patient_id=patient_id)
    return BaseAPIResponse(success=True, data=records, timestamp=utcnow())


@router.get(
    ALLERGY_DETAIL_ROUTE,
    response_model=BaseAPIResponse[AllergyResponse],
)
def get_allergy(
    patient_id: UUID,
    allergy_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = allergy_service.get(db=db, patient_id=patient_id, allergy_id=allergy_id)
    return BaseAPIResponse(success=True, data=record, timestamp=utcnow())


@router.patch(
    ALLERGY_DETAIL_ROUTE,
    response_model=BaseAPIResponse[AllergyResponse],
)
def update_allergy(
    patient_id: UUID,
    allergy_id: UUID,
    allergy_in: AllergyUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = allergy_service.update(
        db=db, patient_id=patient_id, allergy_id=allergy_id, data=allergy_in
    )
    return BaseAPIResponse(success=True, data=record, timestamp=utcnow())


@router.delete(
    ALLERGY_DETAIL_ROUTE,
    response_model=BaseAPIResponse[None],
)
def delete_allergy(
    patient_id: UUID,
    allergy_id: UUID,
    confirm: bool = Query(False, description="Must be true to confirm deletion"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Deletion requires confirm=true query parameter",
        )
    allergy_service.delete(db=db, patient_id=patient_id, allergy_id=allergy_id)
    return BaseAPIResponse(success=True, data=None, timestamp=utcnow())


@router.post(
    DRUG_CHECK_ROUTE,
    response_model=BaseAPIResponse[DrugAllergyCheckResponse],
)
def check_drug_allergy(
    patient_id: UUID,
    body: DrugAllergyCheckRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conflicts = allergy_service.check_drug_allergy(
        db=db, patient_id=patient_id, drug_name=body.drug_name
    )
    return BaseAPIResponse(
        success=True,
        data=DrugAllergyCheckResponse(
            has_conflict=len(conflicts) > 0,
            conflicts=[AllergyResponse.model_validate(c) for c in conflicts],
        ),
        timestamp=utcnow(),
    )
