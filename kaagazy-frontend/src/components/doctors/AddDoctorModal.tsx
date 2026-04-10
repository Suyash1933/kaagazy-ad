// Add Doctor Modal — form to invite a new doctor and create their profile.
// On submit, calls DoctorAPI.create() which will POST /doctors once the backend is live.
// See: doctor.service.ts → createDoctor() for the full backend flow comment.

import React, { useState, useEffect, useRef } from "react";
import { toast } from "react-toastify";
import {
  validateDoctorCreate,
  getFirstDoctorValidationError,
  type DoctorCreateFormInput,
} from "../../schemas/doctor.schema";
import { DoctorAPI } from "../../services/doctor.service";

interface AddDoctorModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess?: () => void;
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

const INITIAL_FORM: DoctorCreateFormInput = {
  firstName: "",
  lastName: "",
  email: "",
  phone: "",
  specialty: "",
  department: "",
  qualification: "",
  experienceYears: 0,
  scheduleDays: "Mon-Fri",
  scheduleTime: "",
  room: "",
  consultationFee: 0,
};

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

// Returns Tailwind border/ring classes for an input — red when there is an error.
const inputCls = (error?: string) =>
  `w-full h-10 px-3 rounded-xl border text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 transition-colors ${
    error
      ? "border-red-300 focus:ring-red-200 focus:border-red-400"
      : "border-slate-200 focus:ring-indigo-200 focus:border-indigo-400"
  }`;

const AddDoctorModal: React.FC<AddDoctorModalProps> = ({ isOpen, onClose, onSuccess }) => {
  const [form, setForm] = useState<DoctorCreateFormInput>(INITIAL_FORM);
  const [errors, setErrors] = useState<FormErrors>({});
  const [submitting, setSubmitting] = useState(false);
  const firstFieldRef = useRef<HTMLInputElement>(null);

  // Reset form and auto-focus first field each time the modal opens.
  useEffect(() => {
    if (isOpen) {
      setForm(INITIAL_FORM);
      setErrors({});
      setTimeout(() => firstFieldRef.current?.focus(), 80);
    }
  }, [isOpen]);

  // Close on Escape key for keyboard accessibility.
  useEffect(() => {
    if (!isOpen) return;
    const handler = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    document.addEventListener("keydown", handler);
    return () => document.removeEventListener("keydown", handler);
  }, [isOpen, onClose]);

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
      // Map each Zod issue to its field key for inline display.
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
      await DoctorAPI.create(result.data);
      toast.success(`Dr. ${form.firstName} ${form.lastName} added successfully`);
      onSuccess?.();
      onClose();
    } catch (err: unknown) {
      const msg =
        err instanceof Error ? err.message : "Failed to add doctor. Please try again.";
      toast.error(msg);
    } finally {
      setSubmitting(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/40 backdrop-blur-sm"
        onClick={onClose}
      />

      {/* Modal panel */}
      <div className="relative z-10 bg-white rounded-2xl shadow-2xl w-full max-w-2xl mx-4 max-h-[90vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-5 border-b border-slate-100">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Add Doctor</h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Creates a Cognito login and doctor profile for the new doctor.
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
                ref={firstFieldRef}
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
              {/* Email becomes the Cognito username — must be unique in the User Pool. */}
              <input
                type="email"
                value={form.email}
                onChange={(e) => set("email", e.target.value)}
                placeholder="doctor@clinic.com"
                className={inputCls(errors.email)}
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
            form=""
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
                Adding...
              </>
            ) : (
              "Add Doctor"
            )}
          </button>
        </div>
      </div>
    </div>
  );
};

export default AddDoctorModal;
