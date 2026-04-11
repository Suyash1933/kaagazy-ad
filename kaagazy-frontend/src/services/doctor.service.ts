import { apiRequest } from "./api.client";

export interface AvailabilitySchedule {
  schedule_id: string;
  doctor_id: string;
  day_of_week: number;
  start_time: string;
  end_time: string;
  slot_duration_minutes: number;
  is_active: boolean;
}

export interface DoctorListItem {
  doctor_id: string;
  name: string;
  specialization: string;
  department: string;
  registration_number: string | null;
  qualifications: string | null;
  experience_years: number | null;
  consultation_fee: number | null;
  room_location: string | null;
  status: string;
  is_active: boolean;
  availability_schedules: AvailabilitySchedule[];
}

export interface DoctorFull extends DoctorListItem {
  clinic_id: string;
  user_id: string | null;
  phone: string | null;
  email: string | null;
  created_at: string;
  updated_at: string;
}

export interface DoctorCreatePayload {
  name: string;
  specialization: string;
  department: string;
  registration_number?: string;
  qualifications?: string;
  experience_years?: number;
  consultation_fee?: number;
  room_location?: string;
  phone?: string;
  email?: string;
  status?: string;
  availability_schedules?: {
    day_of_week: number;
    start_time: string;
    end_time: string;
    slot_duration_minutes: number;
  }[];
}

export interface DoctorUpdatePayload extends Partial<DoctorCreatePayload> {
  is_active?: boolean;
}

export const DoctorAPI = {
  list: (params?: { search?: string; department?: string; is_active?: boolean }): Promise<DoctorListItem[]> => {
    const qs = new URLSearchParams();
    if (params?.search) qs.set("search", params.search);
    if (params?.department) qs.set("department", params.department);
    if (params?.is_active !== undefined) qs.set("is_active", String(params.is_active));
    const query = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest<DoctorListItem[]>(`/doctors${query}`);
  },
  get: (id: string): Promise<DoctorFull> => apiRequest<DoctorFull>(`/doctors/${id}`),
  create: (data: DoctorCreatePayload): Promise<DoctorFull> =>
    apiRequest<DoctorFull>("/doctors", { method: "POST", body: JSON.stringify(data) }),
  update: (id: string, data: DoctorUpdatePayload): Promise<DoctorFull> =>
    apiRequest<DoctorFull>(`/doctors/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  getDepartments: (): Promise<string[]> => apiRequest<string[]>("/doctors/departments"),
  delete: (id: string): Promise<void> =>
    apiRequest<void>(`/doctors/${id}`, { method: "DELETE" }),
};