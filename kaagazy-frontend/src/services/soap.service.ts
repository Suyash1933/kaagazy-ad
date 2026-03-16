import { fetchAuthSession } from "aws-amplify/auth";

const API_BASE_URL =
  process.env.REACT_APP_API_BASE_URL || "http://localhost:8000/api/v1";

export class SoapApiError extends Error {
  public statusCode: number;
  constructor(message: string, statusCode: number) {
    super(message);
    this.name = "SoapApiError";
    this.statusCode = statusCode;
  }
}

async function apiRequest<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  try {
    const session = await fetchAuthSession();
    const token = session.tokens?.idToken?.toString();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  } catch { /* dev: AUTH_ENABLED=False */ }

  const response = await fetch(url, { ...options, headers: { ...headers, ...(options.headers as Record<string, string>) } });

  if (!response.ok) {
    let msg = `HTTP ${response.status}`;
    try {
      const err = await response.json();
      msg = err.error?.message || err.detail || err.message || msg;
    } catch { /* ignore */ }
    throw new SoapApiError(msg, response.status);
  }
  if (response.status === 204) return null as T;
  const data = await response.json();
  if (data && typeof data === "object" && "success" in data && "data" in data) return data.data as T;
  return data as T;
}

export interface SoapNotePayload {
  chief_complaint?: string;
  hpi?: string;
  ros?: string;
  physical_exam?: string;
  lab_results?: string;
  primary_dx?: string;
  differential_dx?: string;
  clinical_impression?: string;
  medications_text?: string;
  procedures?: string;
  follow_up?: string;
  patient_education?: string;
  referrals?: string;
}

export interface SoapNoteResponse extends SoapNotePayload {
  soap_note_id: string;
  visit_id: string;
  created_at: string;
  updated_at: string;
  created_by: string;
}

export interface UserInfo {
  user_id: string;
  first_name: string;
  last_name: string;
  role: string;
}

export const SoapAPI = {
  upsertNote(visitId: string, payload: SoapNotePayload): Promise<SoapNoteResponse> {
    return apiRequest<SoapNoteResponse>(`/visits/${visitId}/soap-note`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },

  getNote(visitId: string): Promise<SoapNoteResponse> {
    return apiRequest<SoapNoteResponse>(`/visits/${visitId}/soap-note`);
  },

  getUser(userId: string): Promise<UserInfo> {
    return apiRequest<UserInfo>(`/users/${userId}/info`);
  },
};
