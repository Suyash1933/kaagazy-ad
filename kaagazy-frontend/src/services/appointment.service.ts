import { apiRequest } from "./api.client";

// ─── Types ─────────────────────────────────────────────────────────────────────

export type AppointmentStatus =
  | "scheduled"
  | "confirmed"
  | "in_progress"
  | "completed"
  | "cancelled"
  | "no_show";

export interface AppointmentSlot {
  slot_id: string;
  doctor_id: string;
  clinic_id: string;
  start_time: string;
  end_time: string;
  capacity: number;
  booked_count: number;
  is_blocked: boolean;
  created_at: string;
}

export interface Appointment {
  appointment_id: string;
  clinic_id: string;
  patient_id: string;
  doctor_id: string;
  slot_id: string;
  status: AppointmentStatus;
  notes: string | null;
  cancellation_reason: string | null;
  cancelled_at: string | null;
  rescheduled_to_id: string | null;
  arrived_at: string | null;
  visit_id: string | null;
  booked_by: string | null;
  created_at: string;
  updated_at: string;
}

export interface AppointmentListItem {
  appointment_id: string;
  patient_id: string;
  doctor_id: string;
  slot_id: string;
  status: AppointmentStatus;
  notes: string | null;
  arrived_at: string | null;
  visit_id: string | null;
  created_at: string;
}

export interface WaitlistEntry {
  waitlist_id: string;
  clinic_id: string;
  slot_id: string;
  patient_id: string;
  doctor_id: string;
  position: number;
  notes: string | null;
  is_active: boolean;
  added_by: string | null;
  created_at: string;
}

export type BookAppointmentResult = Appointment | WaitlistEntry;

export function isWaitlistEntry(r: BookAppointmentResult): r is WaitlistEntry {
  return "waitlist_id" in r;
}

// ─── Slot create payload ───────────────────────────────────────────────────────

export interface SlotCreatePayload {
  doctor_id: string;
  start_time: string; // ISO
  end_time: string;   // ISO
  capacity?: number;
}

// ─── Appointment create payload ────────────────────────────────────────────────

export interface AppointmentCreatePayload {
  patient_id: string;
  doctor_id: string;
  slot_id: string;
  notes?: string;
}

// ─── API object ───────────────────────────────────────────────────────────────

export interface AppointmentReminder {
  reminder_id: string;
  appointment_id: string;
  channel: "sms" | "whatsapp" | "email";
  status: "pending" | "sent" | "delivered" | "opened" | "failed";
  sent_at: string | null;
  updated_at: string;
}

export const AppointmentAPI = {
  // ── Slots ──────────────────────────────────────────────────────────────────
  createSlot: (payload: SlotCreatePayload): Promise<AppointmentSlot> =>
    apiRequest<AppointmentSlot>("/slots", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getSlot: (id: string): Promise<AppointmentSlot> =>
    apiRequest<AppointmentSlot>(`/slots/${id}`),

  listSlots: (params?: {
    doctor_id?: string;
    date?: string;
    start_date?: string;
    end_date?: string;
    auto_generate?: boolean;
  }): Promise<AppointmentSlot[]> => {
    const qs = new URLSearchParams();
    if (params?.doctor_id) qs.set("doctor_id", params.doctor_id);
    if (params?.date) qs.set("date", params.date);
    if (params?.start_date) qs.set("start_date", params.start_date);
    if (params?.end_date) qs.set("end_date", params.end_date);
    if (params?.auto_generate) qs.set("auto_generate", "true");
    const q = qs.toString();
    return apiRequest<AppointmentSlot[]>(`/slots${q ? `?${q}` : ""}`);
  },

  // ── Appointments CRUD ──────────────────────────────────────────────────────
  book: (payload: AppointmentCreatePayload): Promise<BookAppointmentResult> =>
    apiRequest<BookAppointmentResult>("/appointments", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  list: (params?: {
    doctor_id?: string;
    patient_id?: string;
    date?: string;
    start_date?: string;
    end_date?: string;
  }): Promise<AppointmentListItem[]> => {
    const qs = new URLSearchParams();
    if (params?.doctor_id) qs.set("doctor_id", params.doctor_id);
    if (params?.patient_id) qs.set("patient_id", params.patient_id);
    if (params?.date) qs.set("date", params.date);
    if (params?.start_date) qs.set("start_date", params.start_date);
    if (params?.end_date) qs.set("end_date", params.end_date);
    const q = qs.toString();
    return apiRequest<AppointmentListItem[]>(`/appointments${q ? `?${q}` : ""}`);
  },

  get: (id: string): Promise<Appointment> =>
    apiRequest<Appointment>(`/appointments/${id}`),

  // ── Status transitions ─────────────────────────────────────────────────────
  confirm: (id: string): Promise<Appointment> =>
    apiRequest<Appointment>(`/appointments/${id}/confirm`, { method: "PUT" }),

  cancel: (id: string, cancellation_reason: string): Promise<Appointment> =>
    apiRequest<Appointment>(`/appointments/${id}/cancel`, {
      method: "PUT",
      body: JSON.stringify({ cancellation_reason }),
    }),

  reschedule: (id: string, new_slot_id: string, notes?: string): Promise<Appointment> =>
    apiRequest<Appointment>(`/appointments/${id}/reschedule`, {
      method: "PUT",
      body: JSON.stringify({ new_slot_id, notes }),
    }),

  checkin: (id: string): Promise<{ appointment_id: string; status: string; arrived_at: string }> =>
    apiRequest(`/appointments/${id}/checkin`, { method: "POST" }),

  complete: (id: string): Promise<Appointment> =>
    apiRequest<Appointment>(`/appointments/${id}/complete`, { method: "PUT" }),

  noShow: (id: string): Promise<Appointment> =>
    apiRequest<Appointment>(`/appointments/${id}/no-show`, { method: "PUT" }),

  getReminders: (id: string): Promise<AppointmentReminder[]> =>
    apiRequest<AppointmentReminder[]>(`/appointments/${id}/reminders`),

  updateReminderStatus: (
    id: string,
    channel: string,
    status: string,
    sent_at?: string,
  ): Promise<AppointmentReminder> =>
    apiRequest<AppointmentReminder>(`/appointments/${id}/reminders/${channel}`, {
      method: "PUT",
      body: JSON.stringify({ status, sent_at }),
    }),
};