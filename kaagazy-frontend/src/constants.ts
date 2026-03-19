// ─── Environment ──────────────────────────────────────────────────────────────

export const IS_DEV = process.env.NODE_ENV === "development";

// ─── API ──────────────────────────────────────────────────────────────────────

/** Base URL for all backend API calls. Override with REACT_APP_API_BASE_URL in .env */
export const API_BASE_URL =
  process.env.REACT_APP_API_BASE_URL || "http://localhost:8000/api/v1";

// ─── Dev seed identifiers ─────────────────────────────────────────────────────
// These match scripts/seed_dev.py and the backend MOCK_USER_ID (AUTH_ENABLED=False).
// Used as fallbacks in development when URL params are absent.

export const DEV_PATIENT_ID = "44444444-4444-4444-4444-444444444444";
export const DEV_DOCTOR_ID  = "11111111-1111-1111-1111-111111111111";
