from typing import Any, List
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user
from app.core.db import get_db
from app.core.responses import BaseAPIResponse
from app.modules.clinic.schemas import ClinicCreate, ClinicResponse
from app.modules.clinic.services import clinic_service
from app.modules.user.schemas import (
    OnboardingProfileCreate,
    OnboardingStatus,
    OnboardingStatusResponse,
)
from app.modules.user.services import user_service

router = APIRouter()


@router.get(
    "/onboarding/status",
    response_model=BaseAPIResponse[OnboardingStatusResponse],
)
def get_onboarding_status(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """
    Get the current onboarding status of the user.
    Auto-creates the user row if it doesn't exist (e.g. fresh Cognito signup).
    """
    user = user_service.get_or_create_user(db, current_user.user_id, current_user.email)

    return BaseAPIResponse(
        success=True,
        data=OnboardingStatusResponse(
            onboarding_status=user.onboarding_status,
            user_id=user.user_id,
            clinic_id=user.clinic_id,
        ),
    )


@router.post(
    "/onboarding/profile",
    response_model=BaseAPIResponse[Any],
)
def save_profile(
    profile_in: OnboardingProfileCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """
    Save user profile details (name, role, phone).
    Advances status from PROFILE_PENDING -> CLINIC_DETAILS_PENDING.
    """
    # Ensure user exists before updating
    user = user_service.get_or_create_user(db, current_user.user_id, current_user.email)

    user = user_service.update_profile(db, user, profile_in)

    # Advance status if still in profile pending
    if user.onboarding_status == OnboardingStatus.PROFILE_PENDING:
        user_service.update_onboarding_status(
            db, user.user_id, OnboardingStatus.CLINIC_DETAILS_PENDING
        )

    return BaseAPIResponse(success=True, data={"message": "Profile saved successfully"})


@router.post(
    "/onboarding/clinic",
    response_model=BaseAPIResponse[ClinicResponse],
    status_code=status.HTTP_201_CREATED,
)
def save_clinic(
    clinic_in: ClinicCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """
    Create a new clinic and link it to the user.
    Advances status from CLINIC_DETAILS_PENDING -> EMAIL_VERIFICATION_PENDING.
    """
    # Ensure user row exists before creating clinic
    user_service.get_or_create_user(db, current_user.user_id, current_user.email)

    clinic = clinic_service.create_clinic(
        db, clinic_in, created_by=current_user.user_id
    )

    # Link clinic to user and advance status
    user_service.update_onboarding_status(
        db, current_user.user_id, OnboardingStatus.EMAIL_VERIFICATION_PENDING
    )

    return BaseAPIResponse(success=True, data=clinic)


@router.post(
    "/onboarding/verify-email",
    response_model=BaseAPIResponse[OnboardingStatusResponse],
)
def verify_email(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """
    Mark email as verified (called after successful code verification on frontend).
    Advances status from EMAIL_VERIFICATION_PENDING -> DOCUMENTS_PENDING.
    """
    user = user_service.get_or_create_user(db, current_user.user_id, current_user.email)

    user_service.update_onboarding_status(
        db, current_user.user_id, OnboardingStatus.DOCUMENTS_PENDING
    )

    return BaseAPIResponse(
        success=True,
        data=OnboardingStatusResponse(
            onboarding_status=user.onboarding_status,
            user_id=user.user_id,
            clinic_id=user.clinic_id,
        ),
    )


@router.post(
    "/onboarding/documents",
    response_model=BaseAPIResponse[Any],
)
def upload_documents(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """
    Placeholder for document upload.
    For now, just marks onboarding as COMPLETED.
    """
    user = user_service.get_or_create_user(db, current_user.user_id, current_user.email)

    user_service.update_onboarding_status(
        db, current_user.user_id, OnboardingStatus.COMPLETED
    )

    return BaseAPIResponse(success=True, data={"message": "Documents uploaded successfully"})


@router.get(
    "/onboarding/documents",
    response_model=BaseAPIResponse[List[Any]],
)
def list_documents(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    return BaseAPIResponse(success=True, data=[])
