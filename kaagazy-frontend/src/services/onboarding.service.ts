import { fetchAuthSession } from "aws-amplify/auth";

const API_BASE_URL =
  process.env.REACT_APP_API_BASE_URL || "http://localhost:8000/api/v1";

export class OnboardingApiError extends Error {
  public statusCode: number;

  constructor(message: string, statusCode: number) {
    super(message);
    this.name = "OnboardingApiError";
    this.statusCode = statusCode;
  }
}

/** Makes an authenticated API request to the specified endpoint and returns the parsed response data of type T. */
async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;

  const headers: Record<string, string> = {};

  if (!(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }

  try {
    const session = await fetchAuthSession({ forceRefresh: false });
    const token = session.tokens?.idToken?.toString();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
  } catch {
    // not authenticated — request proceeds without a token
  }

  const config: RequestInit = {
    ...options,
    headers: {
      ...headers,
      ...(options.headers as Record<string, string>),
    },
  };

  const response = await fetch(url, config);

  if (!response.ok) {
    let errorMessage: string;
    try {
      const errorData = await response.json();
      errorMessage =
        errorData.error?.message ||
        errorData.message ||
        errorData.detail ||
        `HTTP ${response.status}`;
    } catch {
      errorMessage = response.statusText;
    }
    throw new OnboardingApiError(errorMessage, response.status);
  }

  if (response.status === 204) return null as T;

  const data = await response.json();
  if (data && typeof data === "object" && "success" in data && "data" in data) {
    return data.data as T;
  }
  return data as T;
}

export interface OnboardingStatusData {
  onboarding_status: string;
  user_id: string;
  clinic_id: string | null;
}

export interface ClinicData {
  clinic_id: string;
  name: string;
  location: string;
  company_size?: string;
  website?: string;
}

export interface DocumentData {
  document_id: string;
  document_type: string;
  file_name: string;
  file_path: string;
}

export interface DocumentUrlsData {
  doc_aadhar_url: string | null;
  doc_medical_registration_url: string | null;
  doc_medical_degree_url: string | null;
  doc_experience_url: string | null;
}

export interface PresignedUrlEntry {
  upload_url: string | null;
  s3_key: string;
}

export interface DocumentPresignedUrlSet {
  doc_aadhar: PresignedUrlEntry;
  doc_medical_registration: PresignedUrlEntry;
  doc_medical_degree: PresignedUrlEntry;
  doc_experience: PresignedUrlEntry;
  s3_enabled: boolean;
}

export const OnboardingAPI = {
  setRole(role: string): Promise<{ message: string }> {
    return apiRequest<{ message: string }>("/auth/role", {
      method: "POST",
      body: JSON.stringify({ role }),
    });
  },

  getMe(): Promise<{ role: string }> {
    return apiRequest<{ role: string }>("/auth/me");
  },

  getStatus(): Promise<OnboardingStatusData> {
    return apiRequest<OnboardingStatusData>("/onboarding/status");
  },

  getClinic(): Promise<ClinicData> {
    return apiRequest<ClinicData>("/onboarding/clinic");
  },

  saveClinic(data: {
    name: string;
    location: string;
    company_size?: string;
    website?: string;
  }): Promise<ClinicData> {
    return apiRequest<ClinicData>("/onboarding/clinic", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  updateClinic(data: {
    name: string;
    location: string;
    company_size?: string;
    website?: string;
  }): Promise<ClinicData> {
    return apiRequest<ClinicData>("/onboarding/clinic", {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  },

  getPresignedUrls(): Promise<DocumentPresignedUrlSet> {
    return apiRequest<DocumentPresignedUrlSet>("/onboarding/documents/presigned-urls");
  },

  submitDocuments(uploadedKeys: Record<string, string> = {}): Promise<{ message: string }> {
    return apiRequest<{ message: string }>("/onboarding/documents", {
      method: "POST",
      body: JSON.stringify({ uploaded_keys: uploadedKeys }),
    });
  },

  verifyEmail(): Promise<OnboardingStatusData> {
    return apiRequest<OnboardingStatusData>("/onboarding/verify-email", {
      method: "POST",
      body: JSON.stringify({}),
    });
  },

  uploadDocument(
    documentType: string,
    file: File
  ): Promise<DocumentData> {
    const formData = new FormData();
    formData.append("document_type", documentType);
    formData.append("file", file);

    return apiRequest<DocumentData>("/onboarding/documents", {
      method: "POST",
      body: formData,
    });
  },

  listDocuments(): Promise<DocumentUrlsData> {
    return apiRequest<DocumentUrlsData>("/onboarding/documents");
  },

  getDocumentViewUrl(docField: string): Promise<{ view_url: string }> {
    return apiRequest<{ view_url: string }>(
      `/onboarding/documents/view-url?doc_field=${encodeURIComponent(docField)}`
    );
  },
};
