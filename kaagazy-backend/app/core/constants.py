"""
Central constants for the Kaagazy EMR backend.
Add module-specific sections below as the codebase grows.
"""

from uuid import UUID

# ── Authorization ─────────────────────────────────────────────────────────────

# 403 detail string used by all clinic-ownership checks.
ACCESS_DENIED_DETAIL = "Access denied"

# ── Auth / Dependencies ───────────────────────────────────────────────────────

# Fixed mock identity used when AUTH_ENABLED=False (dev/test only).
# A predictable UUID is required so DB foreign-key constraints pass in tests.
MOCK_USER_ID = UUID("11111111-1111-1111-1111-111111111111")
MOCK_EMAIL = "mock@test.com"
MOCK_ROLE = "Doctor"

# Environments where AUTH_ENABLED=False is permitted (enforced at startup too).
AUTH_DISABLED_ALLOWED_ENVS = {"local", "development", "test"}

# ── API Routes ────────────────────────────────────────────────────────────────

PATIENTS_ROUTE = "/patients"
PATIENT_DETAIL_ROUTE = "/patients/{patient_id}"
ALLERGY_ROUTE = "/patients/{patient_id}/allergies"
ALLERGY_DETAIL_ROUTE = "/patients/{patient_id}/allergies/{allergy_id}"
DRUG_CHECK_ROUTE = "/patients/{patient_id}/allergies/check-drug"

# ── HTTP / Exception Codes ────────────────────────────────────────────────────

HTTP_STATUS_TO_CODE = {
    400: "BAD_REQUEST",
    401: "AUTHENTICATION_ERROR",
    403: "AUTHENTICATION_ERROR",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
}

HTTP_ERROR_CODE = "HTTP_ERROR"
INTERNAL_SERVER_ERROR_CODE = "INTERNAL_SERVER_ERROR"

# ── Storage / S3 ──────────────────────────────────────────────────────────────

S3_PUT_OPERATION = "put_object"
CLINIC_PATH_PREFIX = "clinics"
DUMMY_PATH_PREFIX = "dummy"

# Domain-level document field names shared between storage and onboarding.
# StorageService uses these as S3 key prefixes; onboarding.py validates uploaded
# keys against this list. DOC_NAMES (the actual S3 filename segments) lives in
# storage.py because it is an internal implementation detail of StorageService.
DOC_FIELDS = [
    "doc_aadhar",
    "doc_medical_registration",
    "doc_medical_degree",
    "doc_experience",
]
