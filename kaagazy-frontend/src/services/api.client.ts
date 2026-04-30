import { fetchAuthSession } from "aws-amplify/auth";

import { API_BASE_URL } from "../constants";
import { ApiError, ApiErrorDetail } from "./api.errors";

export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;
  const headers: Record<string, string> = {};

  // FormData manages its own Content-Type boundary — don't override it.
  if (!(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }

  // Skip ngrok's browser warning page for free-tier tunnels.
  headers["ngrok-skip-browser-warning"] = "true";


  try {
    // forceRefresh: false — use cached tokens; avoids a network round-trip that can
    // block indefinitely if Amplify hasn't finished initializing.
    const session = await fetchAuthSession({ forceRefresh: false });
    // ID token carries email, name, and custom:role claims the backend reads from JWT.
    const token = session.tokens?.idToken?.toString();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  } catch {
    // Not authenticated — backend handles AUTH_ENABLED=False in dev.
  }

  const response = await fetch(url, {
    ...options,
    headers: { ...headers, ...(options.headers as Record<string, string>) },
  });

  if (!response.ok) {
    let message = `HTTP ${response.status}`;
    let details: ApiErrorDetail = {};
    try {
      const body = await response.json();
      if (body.error?.message) {
        // Standard BaseAPIResponse envelope: { success: false, error: { code, message, details } }
        message = body.error.message;
        if (body.error.details?.field) {
          details = { field: body.error.details.field, code: body.error.code };
        }
      } else if (body.message) {
        message = body.message;
      } else if (Array.isArray(body.detail)) {
        // Pydantic 422 without custom error handler — map each loc+msg pair to a readable string.
        message = body.detail
          .map((e: { loc?: string[]; msg?: string }) => {
            const field = e.loc?.slice(1).join(".") ?? "field";
            return `${e.msg ?? "Validation error"} (${field})`;
          })
          .join("; ");
      } else if (body.detail) {
        message = String(body.detail);
      }
    } catch { /* JSON parse failed — keep HTTP status fallback */ }
    throw new ApiError(message, response.status, details);
  }

  if (response.status === 204) return null as T;

  const data = await response.json();
  // Unwrap BaseAPIResponse envelope: { success, data, timestamp }
  if (data && typeof data === "object" && "success" in data && "data" in data) {
    return data.data as T;
  }
  return data as T;
}
