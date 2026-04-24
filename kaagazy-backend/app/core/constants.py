"""Central constants for the Kaagazy EMR backend."""

from uuid import UUID

# ── Authorization ─────────────────────────────────────────────────────────────

# Kept here for backwards-compat; canonical source is error_messages.ACCESS_DENIED.
ACCESS_DENIED_DETAIL = "Access denied"

# ── Mock identity (AUTH_ENABLED=False only) ───────────────────────────────────

MOCK_USER_ID = UUID("11111111-1111-1111-1111-111111111111")
MOCK_EMAIL = "mock@test.com"
# Least-privilege default. The mock user is seeded with Doctor role on first DB creation.
# For admin-only flows in dev, run: UPDATE users SET role='Admin' WHERE user_id='11111111-...'
MOCK_ROLE = "Doctor"

# Environments where AUTH_ENABLED=False is permitted (enforced at startup).
AUTH_DISABLED_ALLOWED_ENVS = {"local", "development", "test"}

# ── User roles ────────────────────────────────────────────────────────────────

ROLE_DOCTOR = "Doctor"
ROLE_ADMIN = "Admin"
ROLE_RECEPTIONIST = "Receptionist"

# ── API Routes ────────────────────────────────────────────────────────────────

PATIENTS_ROUTE = "/patients"
PATIENT_DETAIL_ROUTE = "/patients/{patient_id}"
ALLERGY_ROUTE = "/patients/{patient_id}/allergies"
ALLERGY_DETAIL_ROUTE = "/patients/{patient_id}/allergies/{allergy_id}"
DRUG_CHECK_ROUTE = "/patients/{patient_id}/allergies/check-drug"

# ── HTTP / Exception codes ────────────────────────────────────────────────────

HTTP_STATUS_TO_CODE = {
    400: "BAD_REQUEST",
    401: "AUTHENTICATION_ERROR",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    422: "VALIDATION_ERROR",
}

HTTP_ERROR_CODE = "HTTP_ERROR"
INTERNAL_SERVER_ERROR_CODE = "INTERNAL_SERVER_ERROR"

# ── Storage / S3 ──────────────────────────────────────────────────────────────

S3_PUT_OPERATION = "put_object"
CLINIC_PATH_PREFIX = "clinics"
DUMMY_PATH_PREFIX = "dummy"
PRESIGNED_URL_EXPIRY_SECONDS = 900  # 15 minutes

# Domain-level document field names shared between StorageService and onboarding.
# StorageService uses these as S3 key prefixes; onboarding validates uploaded
# keys against this list.
DOC_FIELDS = [
    "doc_aadhar",
    "doc_medical_registration",
    "doc_medical_degree",
    "doc_experience",
]

# Required subset — experience certificate is optional.
REQUIRED_DOC_FIELDS = [
    "doc_aadhar",
    "doc_medical_registration",
    "doc_medical_degree",
]

# ── Test fixtures ─────────────────────────────────────────────────────────────

# Stable UUIDs used as FK seed data in tests.
TEST_CLINIC_A_ID = UUID("22222222-2222-2222-2222-222222222222")
TEST_CLINIC_B_ID = UUID("33333333-3333-3333-3333-333333333333")
