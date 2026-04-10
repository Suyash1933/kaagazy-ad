// Mock service layer for Doctor Management (Phase 1 — no backend yet).
// Each function simulates the real API contract so the UI can be built and tested independently.
// When the backend is ready, replace each function body with the matching apiRequest() call
// documented in the stub comments below. The DoctorAPI export object stays the same.

import type { Doctor, DoctorCreateFormInput, DoctorStats } from "../schemas/doctor.schema";

// ── Mock data ─────────────────────────────────────────────────────────────────
// Six representative doctors covering different departments and statuses.

const MOCK_DOCTORS: Doctor[] = [
  {
    userId: "1",
    firstName: "Rajesh",
    lastName: "Kumar",
    email: "rajesh.kumar@clinic.com",
    phone: "9876543210",
    specialty: "Cardiologist",
    department: "Cardiology",
    qualification: "MBBS, MD (Cardiology)",
    experienceYears: 15,
    scheduleDays: "Mon-Fri",
    scheduleTime: "9 AM - 5 PM",
    room: "Room 201, 2nd Floor",
    consultationFee: 1500,
    rating: 4.8,
    totalPatients: 1245,
    status: "present",
    todayPatients: { total: 5, completed: 1, upcoming: 4 },
    isActive: true,
  },
  {
    userId: "2",
    firstName: "Priya",
    lastName: "Sharma",
    email: "priya.sharma@clinic.com",
    phone: "9876543211",
    specialty: "Dermatologist",
    department: "Dermatology",
    qualification: "MBBS, MD (Dermatology)",
    experienceYears: 10,
    scheduleDays: "Mon-Sat",
    scheduleTime: "10 AM - 6 PM",
    room: "Room 305, 3rd Floor",
    consultationFee: 1200,
    rating: 4.9,
    totalPatients: 987,
    status: "present",
    todayPatients: { total: 3, completed: 0, upcoming: 3 },
    isActive: true,
  },
  {
    userId: "3",
    firstName: "Anjali",
    lastName: "Patel",
    email: "anjali.patel@clinic.com",
    phone: "9876543212",
    specialty: "Orthopedic Surgeon",
    department: "Orthopedics",
    qualification: "MBBS, MS (Orthopedics)",
    experienceYears: 12,
    scheduleDays: "Mon-Fri",
    scheduleTime: "8 AM - 4 PM",
    room: "Room 102, 1st Floor",
    consultationFee: 1800,
    rating: 4.7,
    totalPatients: 1456,
    status: "present",
    todayPatients: { total: 6, completed: 1, upcoming: 5 },
    isActive: true,
  },
  {
    userId: "4",
    firstName: "Vikram",
    lastName: "Singh",
    email: "vikram.singh@clinic.com",
    phone: "9876543213",
    specialty: "Pediatrician",
    department: "Pediatrics",
    qualification: "MBBS, MD (Pediatrics)",
    experienceYears: 8,
    scheduleDays: "Mon-Sat",
    scheduleTime: "9 AM - 5 PM",
    room: "Room 204, 2nd Floor",
    consultationFee: 1000,
    rating: 4.9,
    totalPatients: 756,
    status: "present",
    todayPatients: { total: 3, completed: 0, upcoming: 3 },
    isActive: true,
  },
  {
    userId: "5",
    firstName: "Meera",
    lastName: "Reddy",
    email: "meera.reddy@clinic.com",
    phone: "9876543214",
    specialty: "Neurologist",
    department: "Neurology",
    qualification: "MBBS, DM (Neurology)",
    experienceYears: 18,
    scheduleDays: "Mon-Fri",
    scheduleTime: "10 AM - 6 PM",
    room: "Room 401, 4th Floor",
    consultationFee: 2000,
    rating: 4.6,
    totalPatients: 1678,
    status: "break",
    todayPatients: { total: 3, completed: 0, upcoming: 3 },
    isActive: true,
  },
  {
    userId: "6",
    firstName: "Arjun",
    lastName: "Nair",
    email: "arjun.nair@clinic.com",
    phone: "9876543215",
    specialty: "General Physician",
    department: "General Medicine",
    qualification: "MBBS, MD (Medicine)",
    experienceYears: 6,
    scheduleDays: "Mon-Sat",
    scheduleTime: "8 AM - 2 PM",
    room: "Room 103, 1st Floor",
    consultationFee: 800,
    rating: 4.5,
    totalPatients: 543,
    status: "present",
    todayPatients: { total: 1, completed: 0, upcoming: 1 },
    isActive: true,
  },
];

// Mutable so createDoctor / updateDoctor can keep stats in sync with the list.
const MOCK_STATS: DoctorStats = {
  totalDoctors: 6,
  presentToday: 6,
  departments: 9,
  patientsToday: 21,
};

// ── Service functions ─────────────────────────────────────────────────────────

/**
 * Fetch all doctors for the current clinic.
 * Replace body with: return apiRequest<Doctor[]>(ROUTES.DOCTORS);
 */
export async function getDoctors(): Promise<Doctor[]> {
  // Simulates network latency so loading skeletons are visible during development.
  await new Promise((r) => setTimeout(r, 400));
  return MOCK_DOCTORS;
}

/**
 * Fetch summary stats for the DoctorStatsBar header.
 * Replace body with: return apiRequest<DoctorStats>(ROUTES.DOCTOR_STATS);
 */
export async function getDoctorStats(): Promise<DoctorStats> {
  await new Promise((r) => setTimeout(r, 300));
  return MOCK_STATS;
}

/**
 * Create a new doctor — sends a Cognito invite then stores the profile.
 * Replace body with:
 *   return apiRequest<Doctor>(ROUTES.DOCTORS, { method: "POST", body: JSON.stringify(data) });
 * Backend flow: validate → AdminCreateUser (Cognito) → INSERT users (role=Doctor)
 *               → INSERT doctor_profiles → return joined Doctor record.
 */
export async function createDoctor(data: DoctorCreateFormInput): Promise<Doctor> {
  await new Promise((r) => setTimeout(r, 600));
  const newDoctor: Doctor = {
    // Temporary ID using timestamp; real ID will be the Cognito sub from the backend.
    userId: String(Date.now()),
    firstName: data.firstName,
    lastName: data.lastName,
    email: data.email,
    phone: data.phone,
    specialty: data.specialty,
    department: data.department,
    qualification: data.qualification,
    experienceYears: data.experienceYears,
    scheduleDays: data.scheduleDays,
    scheduleTime: data.scheduleTime,
    room: data.room ?? "",
    consultationFee: data.consultationFee,
    rating: 0,
    totalPatients: 0,
    status: "present",
    todayPatients: { total: 0, completed: 0, upcoming: 0 },
    isActive: true,
  };
  MOCK_DOCTORS.push(newDoctor);
  // Keep MOCK_STATS in sync so the stats bar reflects the new total immediately.
  MOCK_STATS.totalDoctors = MOCK_DOCTORS.length;
  return newDoctor;
}

/**
 * Update profile fields for an existing doctor.
 * Replace body with:
 *   return apiRequest<Doctor>(ROUTES.DOCTOR(userId), { method: "PATCH", body: JSON.stringify(data) });
 * Note: email is excluded from updates because it is the Cognito username.
 */
export async function updateDoctor(
  userId: string,
  data: DoctorCreateFormInput
): Promise<Doctor> {
  await new Promise((r) => setTimeout(r, 500));
  const idx = MOCK_DOCTORS.findIndex((d) => d.userId === userId);
  if (idx === -1) throw new Error("Doctor not found");
  MOCK_DOCTORS[idx] = {
    ...MOCK_DOCTORS[idx],
    firstName: data.firstName,
    lastName: data.lastName,
    email: data.email,
    phone: data.phone,
    specialty: data.specialty,
    department: data.department,
    qualification: data.qualification,
    experienceYears: data.experienceYears,
    scheduleDays: data.scheduleDays,
    scheduleTime: data.scheduleTime,
    room: data.room ?? "",
    consultationFee: data.consultationFee,
  };
  return MOCK_DOCTORS[idx];
}

export const DoctorAPI = {
  getAll: getDoctors,
  getStats: getDoctorStats,
  create: createDoctor,
  update: updateDoctor,
};
