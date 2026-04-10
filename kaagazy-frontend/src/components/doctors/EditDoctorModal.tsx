// Edit Doctor Modal — pre-filled form to update an existing doctor's profile.
// Reuses DoctorCreateFormSchema for validation since the editable fields are identical to create.
// On submit, calls DoctorAPI.update() which will PATCH /doctors/:id once the backend is live.

import React, { useState, useEffect } from "react";
import { toast } from "react-toastify";
import {
  validateDoctorCreate,
  getFirstDoctorValidationError,
  type DoctorCreateFormInput,
} from "../../schemas/doctor.schema";
import type { Doctor } from "../../schemas/doctor.schema";
import { DoctorAPI } from "../../services/doctor.service";

interface EditDoctorModalProps {
  doctor: Doctor;
  onClose: () => void;
  onSuccess?: (updated: Doctor) => void;
}

// Hardcoded until GET /doctors/departments endpoint exists.
const DEPARTMENT_OPTIONS = [
  "Cardiology",
  "Dermatology",
  "Orthopedics",
  "Pediatrics",
  "Neurology",
  "General Medicine",
  "Gynecology",
  "Ophthalmology",
  "ENT",
  "Psychiatry",
  "Radiology",
  "Oncology",
  "Urology",
  "Nephrology",
  "Endocrinology",
];

const SCHEDULE_DAYS_OPTIONS = [
  "Mon-Fri",
  "Mon-Sat",
  "Tue-Sat",
  "Mon-Sun",
  "Mon-Thu",
];

type FormErrors = Partial<Record<keyof DoctorCreateFormInput, string>>;

// Reusable field wrapper — renders label, input slot, and inline error message.
const Field: React.FC<{
  label: string;
  error?: string;
  required?: boolean;
  children: React.ReactNode;
}> = ({ label, error, required, children }) => (
  <div className="flex flex-col gap-1">
    <label className="text-xs font-medium text-slate-600">
      {label}
      {required && <span className="text-red-500 ml-0.5">*</span>}
    </label>
    {children}
    {error && <p className="text-xs text-red-500">{error}</p>}
  </div>
);

// Returns Tailwind classes — grayed out when disabled, red-bordered when there is a validation error.
const inputCls = (error?: string, disabled?: boolean) =>
  `w-full h-10 px-3 rounded-xl border text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 transition-colors ${
    disabled
      ? "bg-slate-50 text-slate-400 cursor-not-allowed border-slate-200"
      : error
      ? "border-red-300 focus:ring-red-200 focus:border-red-400"
      : "border-slate-200 focus:ring-indigo-200 focus:border-indigo-400"
  }`;

const EditDoctorModal: React.FC<EditDoctorModalProps> = ({ doctor, onClose, onSuccess }) => {
  // Pre-fill form with the current doctor values.
  const [form, setForm] = useState<DoctorCreateFormInput>({
    firstName: doctor.firstName,
    lastName: doctor.lastName,
    email: doctor.email,
    phone: doctor.phone ?? "",
    specialty: doctor.specialty,
    department: doctor.department,
    qualification: doctor.qualification,
    experienceYears: doctor.experienceYears,
    scheduleDays: doctor.scheduleDays,
    scheduleTime: doctor.scheduleTime,
    room: doctor.room ?? "",
    consultationFee: doctor.consultationFee,
  });
  const [errors, setErrors] = useState<FormErrors>({});
  const [submitting, setSubmitting] = useState(false);

  // Close on Escape key for keyboard accessibility.
  useEffect(() => {
    const handler = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    document.addEventListener("keydown", handler);
    return () => document.removeEventListener("keydown", handler);
  }, [onClose]);

  // Generic field setter — also clears that field's error on next keystroke.
  const set = <K extends keyof DoctorCreateFormInput>(
    key: K,
    value: DoctorCreateFormInput[K]
  ) => {
    setForm((f) => ({ ...f, [key]: value }));
    if (errors[key]) setErrors((e) => ({ ...e, [key]: undefined }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    const result = validateDoctorCreate(form);
    if (!result.success) {
      const fieldErrors: FormErrors = {};
      for (const issue of result.error.issues) {
        const key = issue.path[0] as keyof DoctorCreateFormInput;
        if (!fieldErrors[key]) fieldErrors[key] = issue.message;
      }
      setErrors(fieldErrors);
      const firstMsg = getFirstDoctorValidationError(result.error);
      if (firstMsg) toast.error(firstMsg);
      return;
    }

    setSubmitting(true);
    try {
      const updated = await DoctorAPI.update(doctor.userId, result.data);
      toast.success(`Dr. ${form.firstName} ${form.lastName} updated successfully`);
      // Broadcast so DoctorManagementPage re-fetches without needing prop drilling.
      window.dispatchEvent(new Event("doctorUpdated"));
      onSuccess?.(updated);
      onClose();
    } catch (err: unknown) {
      const msg =
        err instanceof Error ? err.message : "Failed to update doctor. Please try again.";
      toast.error(msg);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    // z-[60] — sits above DoctorProfileModal (z-50) so it layers correctly on top.
    <div className="fixed inset-0 z-[60] flex items-center justify-center">
      <div
        className="absolute inset-0 bg-black/40 backdrop-blur-sm"
        onClick={onClose}
      />

      <div className="relative z-10 bg-white rounded-2xl shadow-2xl w-full max-w-2xl mx-4 max-h-[90vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-5 border-b border-slate-100">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Edit Doctor Profile</h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Dr. {doctor.firstName} {doctor.lastName} — {doctor.specialty}
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-xl text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors"
            aria-label="Close modal"
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M18 6 6 18"/><path d="m6 6 12 12"/>
            </svg>
          </button>
        </div>

        {/* Scrollable form body */}
        <form onSubmit={handleSubmit} className="overflow-y-auto flex-1 px-6 py-5">
          {/* Section: Personal Info */}
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-3">
            Personal Information
          </p>
          <div className="grid grid-cols-2 gap-4 mb-5">
            <Field label="First Name" error={errors.firstName} required>
              <input
                type="text"
                value={form.firstName}
                onChange={(e) => set("firstName", e.target.value)}
                placeholder="Rajesh"
                className={inputCls(errors.firstName)}
              />
            </Field>
            <Field label="Last Name" error={errors.lastName} required>
              <input
                type="text"
                value={form.lastName}
                onChange={(e) => set("lastName", e.target.value)}
                placeholder="Kumar"
                className={inputCls(errors.lastName)}
              />
            </Field>
            <Field label="Email" error={errors.email} required>
              {/* Email is the Cognito username — changing it would require re-creating the Cognito user. */}
              <input
                type="email"
                value={form.email}
                disabled
                className={inputCls(undefined, true)}
                title="Email cannot be changed as it is the Cognito login username"
              />
            </Field>
            <Field label="Phone" error={errors.phone}>
              <input
                type="tel"
                value={form.phone ?? ""}
                onChange={(e) => set("phone", e.target.value)}
                placeholder="9876543210"
                maxLength={10}
                className={inputCls(errors.phone)}
              />
            </Field>
          </div>

          {/* Section: Professional Info */}
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-3">
            Professional Details
          </p>
          <div className="grid grid-cols-2 gap-4 mb-5">
            <Field label="Specialty" error={errors.specialty} required>
              <input
                type="text"
                value={form.specialty}
                onChange={(e) => set("specialty", e.target.value)}
                placeholder="Cardiologist"
                className={inputCls(errors.specialty)}
              />
            </Field>
            <Field label="Department" error={errors.department} required>
              <select
                value={form.department}
                onChange={(e) => set("department", e.target.value)}
                className={inputCls(errors.department) + " cursor-pointer"}
              >
                <option value="">Select department</option>
                {DEPARTMENT_OPTIONS.map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </Field>
            <Field label="Qualification" error={errors.qualification} required>
              <input
                type="text"
                value={form.qualification}
                onChange={(e) => set("qualification", e.target.value)}
                placeholder="MBBS, MD (Cardiology)"
                className={inputCls(errors.qualification)}
              />
            </Field>
            <Field label="Experience (Years)" error={errors.experienceYears} required>
              <input
                type="number"
                min={0}
                max={60}
                value={form.experienceYears === 0 ? "" : form.experienceYears}
                onChange={(e) => set("experienceYears", Number(e.target.value))}
                placeholder="10"
                className={inputCls(errors.experienceYears)}
              />
            </Field>
            <Field label="Consultation Fee (₹)" error={errors.consultationFee} required>
              <input
                type="number"
                min={0}
                value={form.consultationFee === 0 ? "" : form.consultationFee}
                onChange={(e) => set("consultationFee", Number(e.target.value))}
                placeholder="1500"
                className={inputCls(errors.consultationFee)}
              />
            </Field>
            <Field label="Room / Location" error={errors.room}>
              <input
                type="text"
                value={form.room ?? ""}
                onChange={(e) => set("room", e.target.value)}
                placeholder="Room 201, 2nd Floor"
                className={inputCls(errors.room)}
              />
            </Field>
          </div>

          {/* Section: Schedule */}
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-3">
            Schedule
          </p>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Working Days" error={errors.scheduleDays} required>
              <select
                value={form.scheduleDays}
                onChange={(e) => set("scheduleDays", e.target.value)}
                className={inputCls(errors.scheduleDays) + " cursor-pointer"}
              >
                {SCHEDULE_DAYS_OPTIONS.map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </Field>
            <Field label="Working Hours" error={errors.scheduleTime} required>
              <input
                type="text"
                value={form.scheduleTime}
                onChange={(e) => set("scheduleTime", e.target.value)}
                placeholder="9 AM - 5 PM"
                className={inputCls(errors.scheduleTime)}
              />
            </Field>
          </div>
        </form>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 px-6 py-4 border-t border-slate-100">
          <button
            type="button"
            onClick={onClose}
            disabled={submitting}
            className="px-5 py-2.5 text-sm font-medium rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-50 transition-colors disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            type="submit"
            onClick={handleSubmit}
            disabled={submitting}
            className="px-6 py-2.5 text-sm font-medium rounded-xl bg-indigo-600 text-white hover:bg-indigo-700 active:bg-indigo-800 transition-colors disabled:opacity-60 flex items-center gap-2"
          >
            {submitting ? (
              <>
                <svg className="animate-spin w-4 h-4" viewBox="0 0 24 24" fill="none">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"/>
                </svg>
                Saving...
              </>
            ) : (
              "Save Changes"
            )}
          </button>
        </div>
      </div>
    </div>
  );
};

export default EditDoctorModal;
