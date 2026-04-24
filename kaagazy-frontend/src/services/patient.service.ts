import type { PatientCreateInput, PatientDbRecord } from "../schemas/patient.schema";
import { ROUTES } from "../constants";
import { apiRequest } from "./api.client";

// Re-export for backwards-compat with existing catch blocks.
export { ApiError as PatientApiError } from "./api.errors";

export async function createPatient(data: PatientCreateInput): Promise<PatientDbRecord> {
  return apiRequest<PatientDbRecord>(ROUTES.PATIENTS, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function getPatientById(patientId: string): Promise<PatientDbRecord> {
  return apiRequest<PatientDbRecord>(ROUTES.PATIENT(patientId));
}

export async function updatePatient(
  patientId: string,
  updates: Partial<PatientCreateInput>
): Promise<PatientDbRecord> {
  return apiRequest<PatientDbRecord>(ROUTES.PATIENT(patientId), {
    method: "PATCH",
    body: JSON.stringify(updates),
  });
}

export async function getPatients(): Promise<PatientDbRecord[]> {
  return apiRequest<PatientDbRecord[]>(ROUTES.PATIENTS);
}

export async function deletePatient(patientId: string): Promise<void> {
  return apiRequest<void>(ROUTES.PATIENT(patientId), { method: "DELETE" });
}

export const PatientAPI = {
  create: createPatient,
  getById: getPatientById,
  update: updatePatient,
  getAll: getPatients,
  delete: deletePatient,
};
