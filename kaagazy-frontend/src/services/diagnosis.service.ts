import { fetchAuthSession } from "aws-amplify/auth";
import { API_BASE_URL } from "../constants";

export class DiagnosisApiError extends Error {
  public statusCode: number;
  constructor(message: string, statusCode: number) {
    super(message);
    this.name = "DiagnosisApiError";
    this.statusCode = statusCode;
  }
}

async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;
  const headers: Record<string, string> = { "Content-Type": "application/json" };

  try {
    const session = await fetchAuthSession();
    const token = session.tokens?.idToken?.toString();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  } catch { /* not authenticated — backend AUTH_ENABLED=False in dev */ }

  const response = await fetch(url, { ...options, headers: { ...headers, ...(options.headers as Record<string, string>) } });

  if (!response.ok) {
    let msg = `HTTP ${response.status}`;
    try {
      const err = await response.json();
      msg = err.error?.message || err.detail || err.message || msg;
    } catch { /* ignore */ }
    throw new DiagnosisApiError(msg, response.status);
  }

  if (response.status === 204) return null as T;
  const data = await response.json();
  if (data && typeof data === "object" && "success" in data && "data" in data) return data.data as T;
  return data as T;
}

// ── Types ─────────────────────────────────────────────────────────────────────

export interface VitalsPayload {
  blood_pressure_systolic?: number;
  blood_pressure_diastolic?: number;
  heart_rate?: number;
  respiratory_rate?: number;
  temperature?: number;
  temperature_unit?: "Celsius" | "Fahrenheit";
  oxygen_saturation?: number;
  weight?: number;
  weight_unit?: "kg" | "lbs";
  height?: number;
  height_unit?: "cm" | "inches";
  blood_sugar?: number;
  bmi?: number;
}

export interface CreateVisitPayload {
  patient_id: string;
  doctor_id: string;
  visit_date: string;                  // ISO datetime
  visit_type?: string;
  chief_complaint?: string;
  notes?: string;
  lab_tests?: string[];
  advice?: string;
  follow_up_date?: string;             // YYYY-MM-DD
  vitals?: VitalsPayload;
}

export interface VisitResponse {
  visit_id: string;
  patient_id: string;
  doctor_id: string;
  visit_date: string;
  status: string;
  chief_complaint?: string;
  notes?: string;
  lab_tests?: string[];
  advice?: string;
  follow_up_date?: string;
  sync_version?: number;
}

export interface VisitWithVitalsResponse {
  visit: VisitResponse;
  vitals?: {
    vital_id: string;
    heart_rate?: number;
    blood_pressure_systolic?: number;
    blood_pressure_diastolic?: number;
    temperature?: number;
    oxygen_saturation?: number;
    respiratory_rate?: number;
    bmi?: number;
    blood_sugar?: number;
    height?: number;
    height_unit?: string;
    weight?: number;
    weight_unit?: string;
  } | null;
}

export interface MedicationPayload {
  name: string;
  dosage: string;
  frequency: string;
  route?: string;
  duration?: string;
  quantity?: number;
  instructions?: string;
}

export interface CreatePrescriptionPayload {
  notes?: string;
  medications: MedicationPayload[];
}

export interface MedicationResponse {
  medication_id: string;
  name: string;
  dosage: string;
  frequency: string;
  route?: string;
  duration?: string;
  quantity?: number;
  instructions?: string;
}

export interface PrescriptionResponse {
  prescription_id: string;
  visit_id: string;
  prescribed_by: string;
  prescribed_at: string;
  status: string;
  notes?: string;
  observation?: string;
  medications: MedicationResponse[];
}

// ── API calls ─────────────────────────────────────────────────────────────────

export const DiagnosisAPI = {
  createVisit(payload: CreateVisitPayload): Promise<VisitWithVitalsResponse> {
    return apiRequest<VisitWithVitalsResponse>("/visits", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  patchVisit(
    visitId: string,
    payload: Partial<Omit<CreateVisitPayload, "patient_id" | "doctor_id" | "visit_date">>
  ): Promise<VisitResponse> {
    return apiRequest<VisitResponse>(`/visits/${visitId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  createPrescription(
    visitId: string,
    payload: CreatePrescriptionPayload
  ): Promise<PrescriptionResponse> {
    return apiRequest<PrescriptionResponse>(`/visits/${visitId}/prescriptions`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getVisit(visitId: string): Promise<VisitWithVitalsResponse> {
    return apiRequest<VisitWithVitalsResponse>(`/visits/${visitId}`);
  },

  getPrescriptions(visitId: string): Promise<PrescriptionResponse[]> {
    return apiRequest<PrescriptionResponse[]>(`/visits/${visitId}/prescriptions`);
  },

  getPatient(patientId: string): Promise<PatientInfo> {
    return apiRequest<PatientInfo>(`/patients/${patientId}`);
  },

  finalizeVisit(visitId: string): Promise<VisitResponse> {
    return apiRequest<VisitResponse>(`/visits/${visitId}/finalize`, { method: "POST" });
  },

  updatePrescription(
    visitId: string,
    prescriptionId: string,
    payload: CreatePrescriptionPayload & { medications: MedicationPayload[] }
  ): Promise<PrescriptionResponse> {
    return apiRequest<PrescriptionResponse>(
      `/visits/${visitId}/prescriptions/${prescriptionId}`,
      { method: "PUT", body: JSON.stringify(payload) }
    );
  },

  patchObservation(
    visitId: string,
    prescriptionId: string,
    observation: string
  ): Promise<PrescriptionResponse> {
    return apiRequest<PrescriptionResponse>(
      `/visits/${visitId}/prescriptions/${prescriptionId}/observation`,
      { method: "PATCH", body: JSON.stringify({ observation }) }
    );
  },

  getVitalsTrend(patientId: string, limit = 90): Promise<VitalsTrendPoint[]> {
    return apiRequest<VitalsTrendPoint[]>(
      `/patients/${patientId}/vitals/trend?limit=${limit}`
    );
  },
};

export interface PatientInfo {
  patient_id: string;
  display_id?: string;
  patient_no?: number;
  first_name: string;
  last_name: string;
  date_of_birth: string;   // "YYYY-MM-DD"
  gender: string;
  contact_number?: string;
}

export interface VitalsTrendPoint {
  vital_id: string;
  visit_id: string;
  visit_date: string;
  blood_pressure_systolic?: number;
  blood_pressure_diastolic?: number;
  heart_rate?: number;
  respiratory_rate?: number;
  temperature?: number;
  temperature_unit?: string;
  oxygen_saturation?: number;
  weight?: number;
  weight_unit?: string;
  height?: number;
  height_unit?: string;
  bmi?: number;
  blood_sugar?: number;
}
