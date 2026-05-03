import { ROUTES } from "../constants";
import { apiRequest } from "./api.client";

export { ApiError as OnboardingApiError } from "./api.errors";

// ── Types ──────────────────────────────────────────────────────────────────────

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
  upload_url: string | null;  // null in dev mode — skip actual S3 upload
  s3_key: string;
}

export interface DocumentPresignedUrlSet {
  doc_aadhar: PresignedUrlEntry;
  doc_medical_registration: PresignedUrlEntry;
  doc_medical_degree: PresignedUrlEntry;
  doc_experience: PresignedUrlEntry;
  s3_enabled: boolean;
}

// ── API ────────────────────────────────────────────────────────────────────────

export const OnboardingAPI = {
  setRole(role: string): Promise<{ message: string }> {
    return apiRequest<{ message: string }>(ROUTES.AUTH_ROLE, {
      method: "POST",
      body: JSON.stringify({ role }),
    });
  },

  getMe(): Promise<{ role: string }> {
    return apiRequest<{ role: string }>(ROUTES.AUTH_ME);
  },

  getStatus(): Promise<OnboardingStatusData> {
    return apiRequest<OnboardingStatusData>(ROUTES.ONBOARDING_STATUS);
  },

  getClinic(): Promise<ClinicData> {
    return apiRequest<ClinicData>(ROUTES.ONBOARDING_CLINIC);
  },

  saveClinic(data: { name: string; location: string; company_size?: string; website?: string }): Promise<ClinicData> {
    return apiRequest<ClinicData>(ROUTES.ONBOARDING_CLINIC, {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  updateClinic(data: { name: string; location: string; company_size?: string; website?: string }): Promise<ClinicData> {
    return apiRequest<ClinicData>(ROUTES.ONBOARDING_CLINIC, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  },

  getPresignedUrls(): Promise<DocumentPresignedUrlSet> {
    return apiRequest<DocumentPresignedUrlSet>(ROUTES.ONBOARDING_DOCS_PRESIGNED);
  },

  submitDocuments(uploadedKeys: Record<string, string> = {}): Promise<{ message: string }> {
    return apiRequest<{ message: string }>(ROUTES.ONBOARDING_DOCS, {
      method: "POST",
      body: JSON.stringify({ uploaded_keys: uploadedKeys }),
    });
  },

  verifyEmail(): Promise<OnboardingStatusData> {
    return apiRequest<OnboardingStatusData>(ROUTES.ONBOARDING_VERIFY_EMAIL, {
      method: "POST",
      body: JSON.stringify({}),
    });
  },

  listDocuments(): Promise<DocumentUrlsData> {
    return apiRequest<DocumentUrlsData>(ROUTES.ONBOARDING_DOCS);
  },

  getDocumentViewUrl(docField: string): Promise<{ view_url: string }> {
    return apiRequest<{ view_url: string }>(
      `/onboarding/documents/view-url?doc_field=${encodeURIComponent(docField)}`
    );
  },
};
