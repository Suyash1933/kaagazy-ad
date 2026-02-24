import logging
from typing import Any, List

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import APIRouter, Body, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user
from app.core.config import settings
from app.core.db import get_db
from app.core.responses import BaseAPIResponse
from app.core.storage import storage_service
from app.modules.clinic.schemas import (
    ClinicCreate,
    ClinicDocumentUrls,
    ClinicResponse,
    ClinicUpdate,
    DocumentConfirmRequest,
    DocumentPresignedUrlSet,
    PresignedUrlEntry,
)
from app.modules.clinic.services import clinic_service
from app.modules.user.schemas import (
    OnboardingProfileCreate,
    OnboardingStatus,
    OnboardingStatusResponse,
    UserRole,
)
from app.modules.user.services import user_service

logger = logging.getLogger(__name__)
router = APIRouter()

_VALID_ROLES = {"Admin", "Doctor", "Receptionist"}


class SetRoleRequest(BaseModel):
    role: str


@router.post("/auth/role", response_model=BaseAPIResponse[Any])
def set_role(
    body: SetRoleRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """
    Set custom:role on the Cognito user via the admin API and persist it in
    the users table. Works for both email/password and Google OAuth users —
    the backend uses server-side AWS credentials so the user's access token
    scope doesn't matter.
    """
    if body.role not in _VALID_ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role '{body.role}'. Must be one of {sorted(_VALID_ROLES)}.",
        )

    # ── 1. Try to update Cognito custom:role (best-effort — needs IAM creds) ──
    try:
        cognito_region = settings.AWS_COGNITO_REGION or settings.AWS_REGION
        kwargs: dict = {"region_name": cognito_region}
        if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
            kwargs["aws_access_key_id"] = settings.AWS_ACCESS_KEY_ID
            kwargs["aws_secret_access_key"] = settings.AWS_SECRET_ACCESS_KEY

        cognito = boto3.client("cognito-idp", **kwargs)
        cognito.admin_update_user_attributes(
            UserPoolId=settings.AWS_COGNITO_USER_POOL_ID,
            Username=str(current_user.user_id),
            UserAttributes=[{"Name": "custom:role", "Value": body.role}],
        )
    except Exception as exc:
        # Not fatal — the DB is the authoritative role store.
        logger.warning(
            "Could not update Cognito custom:role for user %s (IAM credentials "
            "may not be configured): %s",
            current_user.user_id,
            exc,
        )

    # ── 2. Persist role in the users table (authoritative) ─────────────────
    try:
        user = user_service.get_or_create_user(
            db, current_user.user_id, current_user.email, body.role
        )
        role_enum = UserRole(body.role)
        if user.role != role_enum:
            user.role = role_enum
            db.commit()
    except Exception as exc:
        logger.error(
            "Failed to persist role in DB for user %s: %s",
            current_user.user_id,
            exc,
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save role. Please try again.",
        )

    return BaseAPIResponse(success=True, data={"message": "Role updated successfully"})


@router.get("/auth/me", response_model=BaseAPIResponse[Any])
def get_me(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """
    Return the current user's role.
    The DB is the authoritative source; the JWT claim is the fallback (covers
    legacy email/password users whose DB record pre-dates role selection).
    """
    try:
        user = user_service.get_user(db, current_user.user_id)
        role = (user.role.value if (user and user.role) else "") or (current_user.role or "")
    except Exception as exc:
        logger.warning("get_me DB lookup failed for %s: %s", current_user.user_id, exc)
        role = current_user.role or ""
    return BaseAPIResponse(success=True, data={"role": role})


def _resolve_onboarding_status(user, db: Session) -> OnboardingStatus:
    """
    Derive the current onboarding status.
    - No clinic yet  → CLINIC_DETAILS_PENDING (not stored anywhere, just derived)
    - Clinic exists  → read onboarding_status from the clinic row
    """
    if user.clinic_id is None:
        return OnboardingStatus.CLINIC_DETAILS_PENDING

    clinic = clinic_service.get_clinic_by_user(db, user.user_id)
    return clinic.onboarding_status if clinic else OnboardingStatus.CLINIC_DETAILS_PENDING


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
    Auto-creates the user row if it doesn't exist.
    Status is derived from the clinic record (or CLINIC_DETAILS_PENDING if no clinic yet).
    """
    try:
        user = user_service.get_or_create_user(
            db, current_user.user_id, current_user.email, current_user.role
        )
        onboarding_status = _resolve_onboarding_status(user, db)
    except Exception as exc:
        # Log the real error so it's visible in the backend terminal, then
        # raise as HTTPException so ExceptionMiddleware (inside CORSMiddleware)
        # handles it — guaranteeing CORS headers on the error response.
        logger.error(
            "Failed to resolve onboarding status for user %s: %s",
            current_user.user_id,
            exc,
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to determine onboarding status: {exc}",
        )

    return BaseAPIResponse(
        success=True,
        data=OnboardingStatusResponse(
            onboarding_status=onboarding_status,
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
    """Save user profile details (name, role, phone)."""
    user = user_service.get_or_create_user(
        db, current_user.user_id, current_user.email, current_user.role
    )
    user_service.update_profile(db, user, profile_in)
    return BaseAPIResponse(success=True, data={"message": "Profile saved successfully"})


@router.get(
    "/onboarding/clinic",
    response_model=BaseAPIResponse[ClinicResponse],
)
def get_clinic(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Return the clinic linked to the current user."""
    clinic = clinic_service.get_clinic_by_user(db, current_user.user_id)
    if not clinic:
        raise HTTPException(status_code=404, detail="No clinic found for this user.")

    return BaseAPIResponse(success=True, data=clinic)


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
    Sets clinic onboarding_status to DOCUMENTS_PENDING.
    Returns 409 if the user already owns a clinic.
    """
    try:
        user_service.get_or_create_user(
            db, current_user.user_id, current_user.email, current_user.role
        )
        clinic = clinic_service.create_clinic(
            db, clinic_in, created_by=current_user.user_id
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(
            "Failed to create clinic for user %s: %s",
            current_user.user_id,
            exc,
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save clinic: {exc}",
        )
    return BaseAPIResponse(success=True, data=clinic)


@router.patch(
    "/onboarding/clinic",
    response_model=BaseAPIResponse[ClinicResponse],
)
def update_clinic(
    clinic_in: ClinicUpdate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """
    Update the clinic that belongs to the current user.
    Does not change onboarding_status (editing, not advancing steps).
    """
    clinic = clinic_service.update_clinic(db, clinic_in, current_user.user_id)
    return BaseAPIResponse(success=True, data=clinic)


@router.get(
    "/onboarding/documents/presigned-urls",
    response_model=BaseAPIResponse[DocumentPresignedUrlSet],
)
def get_document_presigned_urls(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """
    Return presigned S3 PUT URLs for each document type.
    When S3_ENABLED=False, upload_url is None — frontend skips the PUT and calls
    POST /onboarding/documents directly with an empty uploaded_keys dict.
    """
    user = user_service.get_or_create_user(
        db, current_user.user_id, current_user.email, current_user.role
    )
    if not user.clinic_id:
        raise HTTPException(
            status_code=400,
            detail="Complete clinic details first.",
        )
    urls = storage_service.generate_presigned_urls(user.clinic_id)
    return BaseAPIResponse(
        success=True,
        data=DocumentPresignedUrlSet(
            doc_aadhar=PresignedUrlEntry(**urls["doc_aadhar"]),
            doc_medical_registration=PresignedUrlEntry(**urls["doc_medical_registration"]),
            doc_medical_degree=PresignedUrlEntry(**urls["doc_medical_degree"]),
            doc_experience=PresignedUrlEntry(**urls["doc_experience"]),
            s3_enabled=settings.S3_ENABLED,
        ),
    )


@router.post(
    "/onboarding/documents",
    response_model=BaseAPIResponse[Any],
)
def upload_documents(
    confirm: DocumentConfirmRequest = Body(default_factory=DocumentConfirmRequest),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """
    Confirm document upload and advance onboarding.
    When S3_ENABLED=True, builds permanent S3 URLs from the uploaded_keys provided
    by the frontend. When S3_ENABLED=False, saves dummy URLs.
    Advances clinic onboarding_status: DOCUMENTS_PENDING -> EMAIL_VERIFICATION_PENDING.
    """
    user = user_service.get_or_create_user(
        db, current_user.user_id, current_user.email, current_user.role
    )

    if not user.clinic_id:
        raise HTTPException(
            status_code=400,
            detail="Complete clinic details before uploading documents.",
        )

    if settings.S3_ENABLED and confirm.uploaded_keys:
        doc_urls = ClinicDocumentUrls(**{
            f"{field}_url": storage_service.build_permanent_url(key)
            for field, key in confirm.uploaded_keys.items()
            if field in storage_service.DOC_FIELDS
        })
    else:
        doc_urls = ClinicDocumentUrls(**storage_service.build_dummy_urls(user.clinic_id))

    clinic_service.save_document_urls(db, user.clinic_id, doc_urls)
    clinic_service.update_onboarding_status(
        db, user.clinic_id, OnboardingStatus.EMAIL_VERIFICATION_PENDING
    )

    return BaseAPIResponse(success=True, data={"message": "Documents submitted successfully"})


@router.get(
    "/onboarding/documents",
    response_model=BaseAPIResponse[List[Any]],
)
def list_documents(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    return BaseAPIResponse(success=True, data=[])


@router.post(
    "/onboarding/verify-email",
    response_model=BaseAPIResponse[OnboardingStatusResponse],
)
def verify_email(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """
    Mark email as verified.
    Advances clinic onboarding_status: EMAIL_VERIFICATION_PENDING -> COMPLETED.
    """
    user = user_service.get_or_create_user(
        db, current_user.user_id, current_user.email, current_user.role
    )

    if not user.clinic_id:
        raise HTTPException(
            status_code=400,
            detail="Complete clinic details before verifying email.",
        )

    clinic = clinic_service.update_onboarding_status(
        db, user.clinic_id, OnboardingStatus.COMPLETED
    )

    return BaseAPIResponse(
        success=True,
        data=OnboardingStatusResponse(
            onboarding_status=clinic.onboarding_status,
            user_id=user.user_id,
            clinic_id=user.clinic_id,
        ),
    )
