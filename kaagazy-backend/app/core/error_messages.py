"""User-facing error message strings.

Single source of truth for all API error messages. Import from here
rather than scattering literals across service and router modules.
"""

# ── Authentication ─────────────────────────────────────────────────────────────

MISSING_AUTH_HEADER = "Missing authorization header"
AUTH_NOT_CONFIGURED = "Authentication is not properly configured for this environment."

# ── Authorization ──────────────────────────────────────────────────────────────

ACCESS_DENIED = "Access denied"
DOCTOR_ROLE_REQUIRED = "Only licensed physicians may finalize visits."

# ── Resource not found ─────────────────────────────────────────────────────────

VISIT_NOT_FOUND = "Visit not found"
PATIENT_NOT_FOUND = "Patient not found"
PRESCRIPTION_NOT_FOUND = "Prescription not found"
SOAP_NOTE_NOT_FOUND = "SOAP note not found"
USER_NOT_FOUND = "User not found"
CLINIC_NOT_FOUND = "No clinic found for this user"

# ── Domain validation ──────────────────────────────────────────────────────────

INVALID_DOCTOR_ID = "doctor_id does not resolve to a user with the Doctor role"
AT_LEAST_ONE_MEDICATION = "At least one medication is required"
NO_FIELDS_PROVIDED = "No fields provided for update"

# ── Visit state transitions ────────────────────────────────────────────────────

VISIT_ALREADY_FINALIZED = "Visit is already finalized"
VISIT_CANCELLED_NO_FINALIZE = "Cannot finalize a cancelled visit"
VISIT_FINALIZED_NO_UPDATE = "Cannot update a finalized visit"

# Template — format with .format(client=..., server=...) at call site.
SYNC_CONFLICT = (
    "Sync conflict: client version {client} does not match server version {server}. "
    "Fetch the latest record and retry."
)
