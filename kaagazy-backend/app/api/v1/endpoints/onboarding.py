import logging
from typing import Any, List

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, get_current_user
from app.core.audit import write_audit_log
from app.core.auth import get_cognito_client
from app.core.config import settings
from app.core.db import get_db
from app.core.responses import BaseAPIResponse
from app.core.constants import DOC_FIELDS, REQUIRED_DOC_FIELDS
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
    SetRoleRequest,
)
from app.modules.user.services import user_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/auth/role", response_model=BaseAPIResponse[Any])
def set_role(
    body: SetRoleRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """
    Set custom:role on the Cognito user via the admin API and persist it in
    the users table. Only allowed during onboarding (before clinic creation).
    """
    # Role is frozen once a clinic has been created.
    user = user_service.get_or_create_user(
        db,
        current_user.user_id,
        current_user.email,
        current_user.role,
        current_user.first_name,
        current_user.last_name,
    )
    if user.clinic_id is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Role cannot be changed after clinic setup.",
        )

    # ── 1. Try to update Cognito custom:role (best-effort — needs IAM creds) ──
    # current_user.user_id is the Cognito 'sub' claim, which is the Username
    # used by admin_update_user_attributes.
    cognito_synced = True
    try:
        get_cognito_client().admin_update_user_attributes(
            UserPoolId=settings.AWS_COGNITO_USER_POOL_ID,
            Username=str(current_user.user_id),
            UserAttributes=[{"Name": "custom:role", "Value": body.role.value}],
        )
    except (ClientError, BotoCoreError) as exc:
        cognito_synced = False
        logger.warning(
            "Could not update Cognito custom:role for user %s (IAM credentials "
            "may not be configured): %s",
            current_user.user_id,
            type(exc).__name__,
        )
    except Exception as exc:
        cognito_synced = False
        logger.error(
            "Unexpected error updating Cognito custom:role for user %s: %s",
            current_user.user_id,
            type(exc).__name__,
            exc_info=True,
        )

    # ── 2. Persist role in the users table (authoritative) ─────────────────
    try:
        user_service.update_role(db, current_user.user_id, body.role)
    except SQLAlchemyError as exc:
        logger.error(
            "Failed to persist role in DB for user %s: %s",
            current_user.user_id,
            type(exc).__name__,
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save role. Please try again.",
        )

    write_audit_log(
        db,
        current_user.user_id,
        "role_set",
        resource_type="user",
        resource_id=str(current_user.user_id),
        detail=body.role.value,
    )

    data: dict = {"message": "Role updated successfully"}
    if not cognito_synced:
        data["warning"] = (
            "Role saved but Cognito sync failed; JWT will reflect the new role after "
            "the next token refresh."
        )

    return BaseAPIResponse(success=True, data=data)


@router.get("/auth/me", response_model=BaseAPIResponse[Any])
def get_me(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Return the current user's role from the DB (authoritative source)."""
    try:
        user = user_service.get_user(db, current_user.user_id)
    except SQLAlchemyError as exc:
        logger.error(
            "get_me DB query failed for %s: %s",
            current_user.user_id,
            exc,
            exc_info=True,
        )
        raise HTTPException(status_code=500, detail="Could not retrieve user data.")
    # user.role may be a UserRole enum or a raw string (legacy DB rows not yet migrated).
    # getattr handles both: enum.value → string, plain string → string itself.
    role_raw = getattr(user.role, "value", user.role) if (user and user.role) else ""
    role = str(role_raw) or (current_user.role or "")
    return BaseAPIResponse(success=True, data={"role": role})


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
            db,
            current_user.user_id,
            current_user.email,
            current_user.role,
            current_user.first_name,
            current_user.last_name,
        )
        onboarding_status = clinic_service.resolve_onboarding_status(db, user)
    except SQLAlchemyError as exc:
        logger.error(
            "DB error resolving onboarding status for user %s: %s",
            current_user.user_id,
            exc,
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An internal error occurred. Please try again.",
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
    try:
        user = user_service.get_or_create_user(
            db,
            current_user.user_id,
            current_user.email,
            current_user.role,
            current_user.first_name,
            current_user.last_name,
        )
        user_service.update_profile(db, user, profile_in)
    except SQLAlchemyError as exc:
        logger.error(
            "Failed to save profile for user %s: %s",
            current_user.user_id,
            type(exc).__name__,
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save profile. Please try again.",
        )
    write_audit_log(
        db,
        current_user.user_id,
        "profile_updated",
        resource_type="user",
        resource_id=str(current_user.user_id),
    )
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
    user_service.get_or_create_user(
        db,
        current_user.user_id,
        current_user.email,
        current_user.role,
        current_user.first_name,
        current_user.last_name,
    )
    clinic = clinic_service.create_clinic(
        db, clinic_in, created_by=current_user.user_id
    )
    write_audit_log(
        db,
        current_user.user_id,
        "clinic_created",
        resource_type="clinic",
        resource_id=str(clinic.clinic_id),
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
    Not allowed once onboarding is completed.
    """
    user = user_service.get_or_create_user(
        db,
        current_user.user_id,
        current_user.email,
        current_user.role,
        current_user.first_name,
        current_user.last_name,
    )
    current_status = clinic_service.resolve_onboarding_status(db, user)
    if current_status == OnboardingStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Onboarding is already complete. Use the clinic management endpoints to update clinic details.",
        )
    clinic = clinic_service.update_clinic(db, clinic_in, current_user.user_id)
    write_audit_log(
        db,
        current_user.user_id,
        "clinic_updated",
        resource_type="clinic",
        resource_id=str(clinic.clinic_id),
    )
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
    user = user_service.get_user(db, current_user.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    if not user.clinic_id:
        raise HTTPException(
            status_code=400,
            detail="Complete clinic details first.",
        )
    current_status = clinic_service.resolve_onboarding_status(db, user)
    if current_status not in (OnboardingStatus.DOCUMENTS_PENDING, OnboardingStatus.EMAIL_VERIFICATION_PENDING):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document upload step is not available at the current onboarding stage.",
        )
    urls = storage_service.generate_presigned_urls(user.clinic_id)
    return BaseAPIResponse(
        success=True,
        data=DocumentPresignedUrlSet(
            doc_aadhar=PresignedUrlEntry(**urls["doc_aadhar"]),
            doc_medical_registration=PresignedUrlEntry(
                **urls["doc_medical_registration"]
            ),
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
    When S3_ENABLED=True, all required document keys must be present and their
    S3 key prefixes are validated. When S3_ENABLED=False, saves dummy URLs.
    Advances clinic onboarding_status: DOCUMENTS_PENDING -> EMAIL_VERIFICATION_PENDING.
    """
    user = user_service.get_or_create_user(
        db,
        current_user.user_id,
        current_user.email,
        current_user.role,
        current_user.first_name,
        current_user.last_name,
    )

    if not user.clinic_id:
        raise HTTPException(
            status_code=400,
            detail="Complete clinic details before uploading documents.",
        )

    current_status = clinic_service.resolve_onboarding_status(db, user)
    if current_status not in (OnboardingStatus.DOCUMENTS_PENDING, OnboardingStatus.EMAIL_VERIFICATION_PENDING):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document upload is not available at the current onboarding stage.",
        )

    if settings.S3_ENABLED:
        missing = [f for f in REQUIRED_DOC_FIELDS if f not in confirm.uploaded_keys]
        if missing:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Missing required document keys: {', '.join(missing)}",
            )

        expected_prefix = f"clinics/{user.clinic_id}/"
        invalid_keys = [
            key
            for key in confirm.uploaded_keys.values()
            if not key.startswith(expected_prefix)
        ]
        if invalid_keys:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded S3 keys do not match the expected clinic prefix.",
            )

        doc_urls = ClinicDocumentUrls(
            **{
                f"{field}_url": storage_service.build_permanent_url(key)
                for field, key in confirm.uploaded_keys.items()
                if field in DOC_FIELDS
            }
        )
    else:
        doc_urls = ClinicDocumentUrls(
            **storage_service.build_dummy_urls(user.clinic_id)
        )

    clinic_service.save_document_urls(db, user.clinic_id, doc_urls)
    if current_status == OnboardingStatus.DOCUMENTS_PENDING:
        clinic_service.update_onboarding_status(
            db, user.clinic_id, OnboardingStatus.EMAIL_VERIFICATION_PENDING
        )
    write_audit_log(
        db,
        current_user.user_id,
        "documents_submitted",
        resource_type="clinic",
        resource_id=str(user.clinic_id),
    )

    return BaseAPIResponse(
        success=True, data={"message": "Documents submitted successfully"}
    )


@router.get(
    "/onboarding/documents",
    response_model=BaseAPIResponse[Any],
)
def list_documents(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    clinic = clinic_service.get_clinic_by_user(db, current_user.user_id)
    if not clinic:
        return BaseAPIResponse(success=True, data={
            "doc_aadhar_url": None,
            "doc_medical_registration_url": None,
            "doc_medical_degree_url": None,
            "doc_experience_url": None,
        })
    return BaseAPIResponse(success=True, data={
        "doc_aadhar_url": clinic.doc_aadhar_url,
        "doc_medical_registration_url": clinic.doc_medical_registration_url,
        "doc_medical_degree_url": clinic.doc_medical_degree_url,
        "doc_experience_url": clinic.doc_experience_url,
    })


@router.get(
    "/onboarding/documents/view-url",
    response_model=BaseAPIResponse[Any],
)
def get_document_view_url(
    doc_field: str = Query(..., description="e.g. doc_aadhar, doc_medical_registration"),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """
    Generate a short-lived presigned GET URL to view a previously uploaded document.
    The S3 bucket has Block Public Access enabled, so direct URLs return 403.
    """
    if doc_field not in DOC_FIELDS:
        raise HTTPException(status_code=400, detail=f"Invalid doc_field. Must be one of: {', '.join(DOC_FIELDS)}")

    clinic = clinic_service.get_clinic_by_user(db, current_user.user_id)
    if not clinic:
        raise HTTPException(status_code=404, detail="No clinic found for this user.")

    stored_url: str | None = getattr(clinic, f"{doc_field}_url", None)
    if not stored_url:
        raise HTTPException(status_code=404, detail="Document not found.")

    s3_key = storage_service.extract_s3_key_from_url(stored_url)
    if not s3_key:
        raise HTTPException(status_code=400, detail="Cannot determine S3 key from stored URL.")

    try:
        view_url = storage_service.generate_presigned_get_url(s3_key)
    except Exception:
        logger.error("Failed to generate presigned GET URL for %s", doc_field, exc_info=True)
        raise HTTPException(status_code=500, detail="Could not generate view URL.")

    return BaseAPIResponse(success=True, data={"view_url": view_url})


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
        db,
        current_user.user_id,
        current_user.email,
        current_user.role,
        current_user.first_name,
        current_user.last_name,
    )

    if not user.clinic_id:
        raise HTTPException(
            status_code=400,
            detail="Complete clinic details before verifying email.",
        )

    current_status = clinic_service.resolve_onboarding_status(db, user)
    if current_status == OnboardingStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email has already been verified.",
        )
    if current_status != OnboardingStatus.EMAIL_VERIFICATION_PENDING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Complete the document upload step before verifying email.",
        )

    clinic = clinic_service.update_onboarding_status(
        db, user.clinic_id, OnboardingStatus.COMPLETED
    )
    write_audit_log(
        db,
        current_user.user_id,
        "email_verified",
        resource_type="clinic",
        resource_id=str(user.clinic_id),
    )

    return BaseAPIResponse(
        success=True,
        data=OnboardingStatusResponse(
            onboarding_status=clinic.onboarding_status,
            user_id=user.user_id,
            clinic_id=user.clinic_id,
        ),
    )
