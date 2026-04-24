import { z } from "zod";

// ── Enums ─────────────────────────────────────────────────────────────────────

export type DoctorStatus = "present" | "break" | "leave" | "off";

// ── Core Doctor Type ──────────────────────────────────────────────────────────
// Joined shape of User + DoctorProfile returned by the API.
// When the backend is built, GET /doctors and GET /doctors/:id must return this shape.

export interface Doctor {
  userId: string;
  firstName: string;
  lastName: string;
  email: string;
  phone?: string;
  specialty: string;
  department: string;
  qualification: string;
  experienceYears: number;
  scheduleDays: string;    // e.g. "Mon-Fri"
  scheduleTime: string;    // e.g. "9 AM - 5 PM"
  room: string;            // e.g. "Room 201, 2nd Floor"
  consultationFee: number; // INR
  rating: number;          // e.g. 4.8
  totalPatients: number;
  status: DoctorStatus;
  todayPatients: {
    total: number;
    completed: number;
    upcoming: number;
  };
  isActive: boolean;
}

// ── Stats Type ────────────────────────────────────────────────────────────────
// Summary counts shown in the DoctorStatsBar header (totals, active today, etc.).

export interface DoctorStats {
  totalDoctors: number;
  presentToday: number;
  departments: number;
  patientsToday: number;
}

// ── Add / Edit Doctor Form Schema (Zod) ───────────────────────────────────────
// Shared by AddDoctorModal and EditDoctorModal for client-side validation.
// Why reused for edit: the editable fields are identical; email is just disabled in the edit form.

export const DoctorCreateFormSchema = z.object({
  firstName: z
    .string()
    .min(1, "First name is required")
    .max(50, "First name must not exceed 50 characters"),
  lastName: z
    .string()
    .min(1, "Last name is required")
    .max(50, "Last name must not exceed 50 characters"),
  email: z
    .string()
    .min(1, "Email is required")
    .email("Enter a valid email address"),
  phone: z
    .string()
    .optional()
    .refine(
      (val) => !val || /^[6-9]\d{9}$/.test(val),
      "Enter a valid 10-digit Indian mobile number"
    ),
  specialty: z.string().min(1, "Specialty is required"),
  department: z.string().min(1, "Department is required"),
  qualification: z.string().min(1, "Qualification is required"),
  experienceYears: z
    .number({ error: "Experience must be a number" })
    .min(0, "Experience cannot be negative")
    .max(60, "Experience seems too high"),
  scheduleDays: z.string().min(1, "Schedule days are required"),
  scheduleTime: z.string().min(1, "Schedule time is required"),
  room: z.string().optional(),
  consultationFee: z
    .number({ error: "Fee must be a number" })
    .min(0, "Fee cannot be negative"),
});

export type DoctorCreateFormInput = z.infer<typeof DoctorCreateFormSchema>;

// ── Validation helpers ────────────────────────────────────────────────────────

export function validateDoctorCreate(data: unknown) {
  return DoctorCreateFormSchema.safeParse(data);
}

export function getFirstDoctorValidationError(
  errors: z.ZodError
): string | undefined {
  return errors.issues[0]?.message;
}
