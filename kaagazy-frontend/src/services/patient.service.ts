import { fetchAuthSession } from "aws-amplify/auth";
import type { PatientCreateInput, PatientDbRecord } from "../schemas/patient.schema";

const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || "http://localhost:8000/api/v1";
const CLINIC_ID = process.env.REACT_APP_CLINIC_ID || "22222222-2222-2222-2222-222222222222";

interface ApiError {
  message: string;
  field?: string;
  code?: string;
}

export class PatientApiError extends Error {
  public statusCode: number;
  public errors: ApiError[];

  constructor(message: string, statusCode: number, errors: ApiError[] = []) {
    super(message);
    this.name = "PatientApiError";
    this.statusCode = statusCode;
    this.errors = errors;
  }
}

async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;
  
  const defaultHeaders: HeadersInit = {
    "Content-Type": "application/json",
  };

  // Attach Cognito access token if user is authenticated
  try {
    const session = await fetchAuthSession();
    const token = session.tokens?.accessToken?.toString();
    if (token) {
      (defaultHeaders as Record<string, string>)["Authorization"] = `Bearer ${token}`;
    }
  } catch {
    // Not authenticated — proceed without token
  }

  const config: RequestInit = {
    ...options,
    headers: {
      ...defaultHeaders,
      ...options.headers,
    },
  };

  try {
    const response = await fetch(url, config);

    if (!response.ok) {
      let errorData: any;
      try {
        errorData = await response.json();
        console.log("Error response from backend:", errorData);
      } catch {
        errorData = { message: response.statusText };
      }

      // Extract message from nested error object or top-level
      const errorMessage = errorData.error?.message 
        || errorData.message 
        || errorData.detail 
        || `HTTP ${response.status}: ${response.statusText}`;

      throw new PatientApiError(
        errorMessage,
        response.status,
        errorData.errors || []
      );
    }

    // Handle empty responses (204 No Content)
    if (response.status === 204) {
      return null as T;
    }

    // Parse JSON response and unwrap BaseAPIResponse envelope
    const data = await response.json();
    if (data && typeof data === "object" && "success" in data && "data" in data) {
      return data.data as T;
    }
    return data as T;
  } catch (error) {
    // Re-throw PatientApiError as-is
    if (error instanceof PatientApiError) {
      throw error;
    }

    if (error instanceof Error) {
      throw new PatientApiError(
        `Network error: ${error.message}`,
        0,
        []
      );
    }

    throw new PatientApiError("An unknown error occurred", 0, []);
  }
}

export async function createPatient(
  patientData: PatientCreateInput
): Promise<PatientDbRecord> {
  const payload = {
    ...patientData,
    clinic_id: CLINIC_ID,
  };

  console.log("Creating patient with payload:", payload);

  return apiRequest<PatientDbRecord>("/patients", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function getPatientById(
  patientId: string
): Promise<PatientDbRecord> {
  return apiRequest<PatientDbRecord>(`/patients/${patientId}`, {
    method: "GET",
  });
}

export async function updatePatient(
  patientId: string,
  updates: Partial<PatientCreateInput>
): Promise<PatientDbRecord> {
  console.log(`Updating patient ${patientId} with data:`, updates);
  return apiRequest<PatientDbRecord>(`/patients/${patientId}`, {
    method: "PATCH",
    body: JSON.stringify(updates),
  });
}

export async function getPatients(
  clinicId: string = CLINIC_ID
): Promise<PatientDbRecord[]> {
  return apiRequest<PatientDbRecord[]>(`/patients?clinic_id=${clinicId}`, {
    method: "GET",
  });
}

export async function deletePatient(patientId: string): Promise<void> {
  return apiRequest<void>(`/patients/${patientId}`, {
    method: "DELETE",
  });
}

export const PatientAPI = {
  create: createPatient,
  getById: getPatientById,
  update: updatePatient,
  getAll: getPatients,
  delete: deletePatient,
};
