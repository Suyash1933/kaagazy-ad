import { fetchAuthSession } from "aws-amplify/auth";
import type { PatientCreateInput, PatientDbRecord } from "../schemas/patient.schema";
import { API_BASE_URL } from "../constants";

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
      let errorMessage: string;
      if (errorData.error?.message) {
        // BaseAPIResponse error envelope: {success: false, error: {code, message, details}}
        errorMessage = errorData.error.message;
        // Append field info from details if available and not already in message
        if (errorData.error.details?.field && !errorMessage.includes(errorData.error.details.field)) {
          errorMessage = `${errorMessage} (${errorData.error.details.field})`;
        }
      } else if (errorData.message) {
        errorMessage = errorData.message;
      } else if (Array.isArray(errorData.detail)) {
        // FastAPI 422 validation error format (raw, no custom handler)
        errorMessage = errorData.detail
          .map((e: any) => {
            const field = (e.loc as string[] | undefined)?.slice(1).join(".") ?? "field";
            return `${e.msg ?? "Validation error"} (${field})`;
          })
          .join("; ");
      } else if (errorData.detail) {
        errorMessage = String(errorData.detail);
      } else {
        errorMessage = `HTTP ${response.status}: ${response.statusText}`;
      }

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
  return apiRequest<PatientDbRecord>("/patients", {
    method: "POST",
    body: JSON.stringify(patientData),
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

export async function getPatients(): Promise<PatientDbRecord[]> {
  return apiRequest<PatientDbRecord[]>("/patients", {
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
