import { fetchAuthSession } from "aws-amplify/auth";
import { API_BASE_URL } from "../constants";

export class AllergyApiError extends Error {
  public statusCode: number;
  constructor(message: string, statusCode: number) {
    super(message);
    this.name = "AllergyApiError";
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

  const response = await fetch(url, {
    ...options,
    headers: { ...headers, ...(options.headers as Record<string, string>) },
  });

  if (!response.ok) {
    let msg = `HTTP ${response.status}`;
    try {
      const err = await response.json();
      msg = err.error?.message || err.detail || err.message || msg;
    } catch { /* ignore */ }
    throw new AllergyApiError(msg, response.status);
  }

  if (response.status === 204) return null as T;
  const data = await response.json();
  if (data && typeof data === "object" && "success" in data && "data" in data)
    return data.data as T;
  return data as T;
}

// ── Types ──────────────────────────────────────────────────────────────────────

export type AllergySeverity = "Mild" | "Moderate" | "Severe" | "Life-Threatening";
export type AllergyReactionType = "Drug" | "Food" | "Environmental" | "Contact";

export interface AllergyResponse {
  allergy_id: string;
  patient_id: string;
  allergen: string;
  severity: AllergySeverity;
  reaction_type?: AllergyReactionType | null;
  reaction?: string | null;
  verified_date?: string | null;
  notes?: string | null;
  created_at: string;
  is_life_threatening: boolean;
}

export interface AllergyCreate {
  allergen: string;
  severity: AllergySeverity;
  reaction_type?: AllergyReactionType;
  reaction?: string;
  verified_date?: string;
  notes?: string;
}

export interface AllergyUpdate {
  allergen?: string;
  severity?: AllergySeverity;
  reaction_type?: AllergyReactionType | null;
  reaction?: string | null;
  verified_date?: string | null;
  notes?: string | null;
}

export interface DrugCheckConflict {
  allergy_id: string;
  allergen: string;
  severity: AllergySeverity;
  is_life_threatening: boolean;
  reaction?: string | null;
}

export interface DrugCheckResult {
  drug_name: string;
  has_conflict: boolean;
  conflicts: DrugCheckConflict[];
}

// ── API ────────────────────────────────────────────────────────────────────────

export const AllergyAPI = {
  list(patientId: string): Promise<AllergyResponse[]> {
    return apiRequest<AllergyResponse[]>(`/patients/${patientId}/allergies`);
  },

  create(patientId: string, data: AllergyCreate): Promise<AllergyResponse> {
    return apiRequest<AllergyResponse>(`/patients/${patientId}/allergies`, {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  update(
    patientId: string,
    allergyId: string,
    data: AllergyUpdate
  ): Promise<AllergyResponse> {
    return apiRequest<AllergyResponse>(
      `/patients/${patientId}/allergies/${allergyId}`,
      { method: "PATCH", body: JSON.stringify(data) }
    );
  },

  delete(patientId: string, allergyId: string): Promise<null> {
    return apiRequest<null>(
      `/patients/${patientId}/allergies/${allergyId}?confirm=true`,
      { method: "DELETE" }
    );
  },

  checkDrug(patientId: string, drugName: string): Promise<DrugCheckResult> {
    return apiRequest<DrugCheckResult>(
      `/patients/${patientId}/allergies/check-drug`,
      { method: "POST", body: JSON.stringify({ drug_name: drugName }) }
    );
  },
};
