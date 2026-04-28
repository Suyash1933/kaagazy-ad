// ─── Environment ──────────────────────────────────────────────────────────────

export const IS_DEV = process.env.NODE_ENV === "development";

// ─── API ──────────────────────────────────────────────────────────────────────

/** Base URL for all backend API calls. Override via REACT_APP_API_BASE_URL in .env */
const isLocal = window.location.hostname === "localhost";
export const API_BASE_URL =
  process.env.REACT_APP_API_BASE_URL ||
  (isLocal
    ? "http://localhost:8000/api/v1"
    : "https://84t0asi1a3.execute-api.ap-south-1.amazonaws.com/dev/api/v1");

// ─── API routes ───────────────────────────────────────────────────────────────

export const ROUTES = {
  PATIENTS:          "/patients",
  PATIENT:           (id: string) => `/patients/${id}`,
  PATIENT_ALLERGIES: (id: string) => `/patients/${id}/allergies`,
  PATIENT_ALLERGY:   (pid: string, aid: string) => `/patients/${pid}/allergies/${aid}`,
  DRUG_CHECK:        (id: string) => `/patients/${id}/allergies/check-drug`,
  VISITS:            "/visits",
  VISIT:             (id: string) => `/visits/${id}`,
  VISIT_FINALIZE:    (id: string) => `/visits/${id}/finalize`,
  VISIT_VITALS:      (id: string) => `/visits/${id}/vitals`,
  VISIT_SYNC:        "/visits/sync",
  VISIT_PRESCRIPTIONS:   (id: string) => `/visits/${id}/prescriptions`,
  VISIT_PRESCRIPTION:    (vid: string, pid: string) => `/visits/${vid}/prescriptions/${pid}`,
  VISIT_SOAP_NOTE:       (id: string) => `/visits/${id}/soap-note`,
  VITALS_TREND:          (id: string) => `/patients/${id}/vitals/trend`,
  AUTH_ROLE:         "/auth/role",
  AUTH_ME:           "/auth/me",
  ONBOARDING_STATUS: "/onboarding/status",
  ONBOARDING_CLINIC: "/onboarding/clinic",
  ONBOARDING_DOCS:            "/onboarding/documents",
  ONBOARDING_DOCS_PRESIGNED:  "/onboarding/documents/presigned-urls",
  ONBOARDING_VERIFY_EMAIL:    "/onboarding/verify-email",
  USER_INFO:                  (id: string) => `/users/${id}/info`,
  VISIT_PRESCRIPTION_OBS:     (vid: string, pid: string) => `/visits/${vid}/prescriptions/${pid}/observation`,
  DRUGS:                      "/drugs",
  DRUG:                       (id: string) => `/drugs/${id}`,
  DOCTORS:       "/doctors",
  DOCTOR:        (id: string) => `/doctors/${id}`,
  DOCTOR_STATS:  "/doctors/stats",
  SLOTS:               "/slots",
  APPOINTMENTS:        "/appointments",
  APPOINTMENT:         (id: string) => `/appointments/${id}`,
  APPOINTMENT_CONFIRM: (id: string) => `/appointments/${id}/confirm`,
  APPOINTMENT_CANCEL:  (id: string) => `/appointments/${id}/cancel`,
  APPOINTMENT_RESCHEDULE: (id: string) => `/appointments/${id}/reschedule`,
  APPOINTMENT_CHECKIN: (id: string) => `/appointments/${id}/checkin`,
  APPOINTMENT_COMPLETE: (id: string) => `/appointments/${id}/complete`,
  APPOINTMENT_NOSHOW:  (id: string) => `/appointments/${id}/no-show`,
} as const;

// ─── Dev seed identifiers ─────────────────────────────────────────────────────
// Match the backend MOCK_USER_ID (AUTH_ENABLED=False) and scripts/seed_dev.py.
// Used as fallbacks when URL params are absent in development.

export const DEV_PATIENT_ID = "44444444-4444-4444-4444-444444444444";
export const DEV_DOCTOR_ID  = "11111111-1111-1111-1111-111111111111";

// ─── Offline sync / IndexedDB ─────────────────────────────────────────────────

export const OFFLINE_DB_NAME    = "swasthiq_offline";
export const OFFLINE_STORE_NAME = "sync_queue";
export const OFFLINE_DB_VERSION = 1;
export const DEVICE_ID_KEY      = "swasthiq_device_id";

export interface VitalRange {
  unit: string;
  rows: { label: string; color: string; value: string }[];
}

export const VITAL_RANGES: Record<string, VitalRange> = {
  "Heart Rate":     { unit: "bpm",   rows: [{ label: "Low", color: "text-amber-400", value: "< 60" }, { label: "Normal", color: "text-emerald-400", value: "60 – 100" }, { label: "High", color: "text-red-400", value: "> 100" }] },
  "Temperature":    { unit: "°C",    rows: [{ label: "Low", color: "text-amber-400", value: "< 36" }, { label: "Normal", color: "text-emerald-400", value: "36 – 37.5" }, { label: "High", color: "text-red-400", value: "> 37.5" }] },
  "Blood Pressure": { unit: "mmHg",  rows: [{ label: "Low", color: "text-amber-400", value: "< 90/60" }, { label: "Normal", color: "text-emerald-400", value: "90/60 – 140/90" }, { label: "High", color: "text-red-400", value: "> 140/90" }] },
  "SpO2":           { unit: "%",     rows: [{ label: "Low", color: "text-amber-400", value: "< 94" }, { label: "Normal", color: "text-emerald-400", value: "≥ 94" }] },
  "Respiration":    { unit: "/min",  rows: [{ label: "Low", color: "text-amber-400", value: "< 12" }, { label: "Normal", color: "text-emerald-400", value: "12 – 20" }, { label: "High", color: "text-red-400", value: "> 20" }] },
  "BMI":            { unit: "kg/m²", rows: [{ label: "Under", color: "text-amber-400", value: "< 18.5" }, { label: "Normal", color: "text-emerald-400", value: "18.5 – 30" }, { label: "Over", color: "text-red-400", value: "> 30" }] },
  "Blood Sugar":    { unit: "mg/dL", rows: [{ label: "Low", color: "text-amber-400", value: "< 70" }, { label: "Normal", color: "text-emerald-400", value: "70 – 140" }, { label: "High", color: "text-red-400", value: "> 140" }] },
};