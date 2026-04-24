import React, { useState, useRef, useEffect } from "react";
import { toast } from "react-toastify";
import { logger } from "../../utils/logger";
import { validatePatientCreate, getFirstValidationError, type PatientCreateFormInput } from "../../schemas/patient.schema";
import { PatientAPI, PatientApiError } from "../../services/patient.service";
import { INDIAN_STATES } from "../../constants/indianStates";

const COUNTRY_CODES = [
  { dial: "+91",  name: "India"          },
  { dial: "+1",   name: "United States"  },
  { dial: "+1",   name: "Canada"         },
  { dial: "+44",  name: "United Kingdom" },
  { dial: "+971", name: "UAE"            },
  { dial: "+65",  name: "Singapore"      },
  { dial: "+61",  name: "Australia"      },
  { dial: "+49",  name: "Germany"        },
  { dial: "+33",  name: "France"         },
  { dial: "+81",  name: "Japan"          },
  { dial: "+86",  name: "China"          },
  { dial: "+92",  name: "Pakistan"       },
  { dial: "+880", name: "Bangladesh"     },
  { dial: "+94",  name: "Sri Lanka"      },
  { dial: "+977", name: "Nepal"          },
];

const DialSelect: React.FC<{ value: string; onChange: (v: string) => void }> = ({ value, onChange }) => {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const handler = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, [open]);

  return (
    <div ref={ref} className="relative flex-shrink-0">
      <button
        type="button"
        onClick={() => setOpen(o => !o)}
        className="h-11 flex items-center gap-1 pl-3 pr-2 text-xs font-semibold text-slate-700 bg-slate-50 border-r border-slate-200 whitespace-nowrap hover:bg-slate-100 transition-colors"
      >
        {value}
        <svg className="w-3 h-3 text-slate-400 flex-shrink-0" viewBox="0 0 20 20" fill="currentColor">
          <path fillRule="evenodd" d="M5.23 7.21a.75.75 0 011.06.02L10 11.17l3.71-3.94a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0L5.21 8.27a.75.75 0 01.02-1.06z" />
        </svg>
      </button>
      {open && (
        <div className="absolute top-full left-0 mt-1 z-50 bg-white border border-slate-200 rounded-xl shadow-lg py-1 min-w-[160px] max-h-56 overflow-y-auto">
          {COUNTRY_CODES.map((c, i) => (
            <button
              key={i}
              type="button"
              onClick={() => { onChange(c.dial); setOpen(false); }}
              className={`w-full text-left px-3 py-1.5 text-xs hover:bg-slate-50 transition-colors flex items-center justify-between gap-3 ${c.dial === value ? "text-cyan-600 font-semibold" : "text-slate-700"}`}
            >
              <span>{c.name}</span>
              <span className="font-mono text-slate-400">{c.dial}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
};

interface AddPatientModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess?: () => void;
}

const initialFormData: PatientCreateFormInput = {
  first_name: "",
  last_name: "",
  date_of_birth: "",
  gender: "",
  contact_number: "",
  email: "",
  address: "",
  aadhar_number: "",
  alternate_contact_number: "",
  abha_id: "",
  city: "",
  state: "",
  pincode: "",
};

export const AddPatientModal: React.FC<AddPatientModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
}) => {
  const [formData, setFormData] = useState<PatientCreateFormInput>(initialFormData);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [emailError, setEmailError] = useState<string>("");
  const [dialCode,     setDialCode]     = useState("+91");
  const [altDialCode,  setAltDialCode]  = useState("+91");

  const validateEmail = (email: string): string => {
    if (!email) return ""; // Optional field, no error if empty
    
    if (!email.includes("@")) {
      return "Email must contain '@' symbol";
    }
    
    const parts = email.split("@");
    if (parts.length !== 2 || !parts[0] || !parts[1]) {
      return "Invalid email format";
    }
    
    if (!parts[1].includes(".")) {
      return "Email must contain a domain with '.' (e.g., example.com)";
    }
    
    // Check for valid email format
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(email)) {
      return "Invalid email format";
    }
    
    return "";
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
    
    // Validate email on change
    if (name === "email") {
      const error = validateEmail(value);
      setEmailError(error);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    // Validate email before submission
    if (formData.email) {
      const emailValidationError = validateEmail(formData.email);
      if (emailValidationError) {
        toast.error(emailValidationError);
        return;
      }
    }

    const validationResult = validatePatientCreate(formData);

    if (!validationResult.success) {
      const errorMessage = getFirstValidationError(validationResult.error);
      toast.error(errorMessage);
      return;
    }

    if (isSubmitting) return;

    setIsSubmitting(true);

    try {
      // Transform flat data into nested structure for backend
      const d = validationResult.data;
      const contactNum = d.contact_number.startsWith("+91") ? d.contact_number : `+91${d.contact_number}`;
      const altNum = d.alternate_contact_number
        ? (d.alternate_contact_number.startsWith("+91") ? d.alternate_contact_number : `+91${d.alternate_contact_number}`)
        : undefined;

      const payload = {
        first_name: d.first_name,
        last_name: d.last_name,
        date_of_birth: d.date_of_birth,
        gender: d.gender,
        contact_number: contactNum,
        contact: {
          contact_number: contactNum,
          alternate_contact_number: altNum,
          email: d.email || undefined,
          aadhar_number: d.aadhar_number,
          abha_id: d.abha_id || undefined,
        },
        address: {
          address: d.address,
          city: d.city,
          state: d.state,
          pincode: d.pincode,
        },
      };

      const createdPatient = await PatientAPI.create(payload as any);
      
      const firstName = createdPatient?.first_name || validationResult.data.first_name;
      const lastName = createdPatient?.last_name || validationResult.data.last_name;
      
      toast.success(`Patient ${firstName} ${lastName} created successfully!`);

      setFormData(initialFormData);
      onClose();
      
      if (onSuccess) {
        onSuccess();
      }
    } catch (error) {
      logger.error("Error creating patient", error instanceof Error ? error.message : String(error));
      if (error instanceof PatientApiError) {
        toast.error(error.message);
      } else if (error instanceof Error) {
        toast.error(`Failed to create patient: ${error.message}`);
      } else {
        toast.error("An unexpected error occurred. Please try again.");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-end md:items-center justify-center"
      onClick={onClose}
    >
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/30 backdrop-blur-sm"
      />

      {/* Modal */}
      <div
        className="relative w-full md:w-auto md:min-w-[480px] md:max-w-lg max-h-[90vh] bg-white rounded-t-3xl md:rounded-2xl shadow-xl flex flex-col animate-slide-up md:animate-none"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex-shrink-0 px-5 pt-5 pb-3 md:px-6 md:pt-6 md:pb-4 border-b border-slate-100">
          <div className="flex items-start justify-between">
            <div>
              <h2 className="text-lg md:text-xl font-semibold text-slate-800">
                Add New Patient
              </h2>
              <p className="text-xs md:text-sm text-slate-500 mt-0.5">
                Register a new patient in the system
              </p>
            </div>
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg hover:bg-slate-100 transition-colors"
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-slate-400">
                <path d="M18 6L6 18M6 6l12 12"/>
              </svg>
            </button>
          </div>
        </div>

        {/* Form Content - Scrollable */}
        <div className="flex-1 overflow-y-auto px-5 py-4 md:px-6 md:py-5">
          <form id="patient-form" onSubmit={handleSubmit} className="space-y-4">
            {/* First Name and Last Name - Two columns */}
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1.5">
                  First Name <span className="text-red-500">*</span>
                </label>
                <div className="relative">
                  <div className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
                      <circle cx="12" cy="7" r="4"/>
                    </svg>
                  </div>
                  <input
                    type="text"
                    name="first_name"
                    placeholder="First name"
                    value={formData.first_name}
                    onChange={handleChange}
                    required
                    className="w-full h-11 pl-10 pr-4 rounded-xl border border-slate-200 bg-white text-sm text-slate-700 placeholder-slate-400 outline-none focus:border-cyan-400 focus:ring-1 focus:ring-cyan-400 transition-colors"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1.5">
                  Last Name <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  name="last_name"
                  placeholder="Last name"
                  value={formData.last_name}
                  onChange={handleChange}
                  required
                  className="w-full h-11 px-4 rounded-xl border border-slate-200 bg-white text-sm text-slate-700 placeholder-slate-400 outline-none focus:border-cyan-400 focus:ring-1 focus:ring-cyan-400 transition-colors"
                />
              </div>
            </div>

            {/* Date of Birth and Gender - Two columns */}
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1.5">
                  Date of Birth <span className="text-red-500">*</span>
                </label>
                <input
                  type="date"
                  name="date_of_birth"
                  value={formData.date_of_birth}
                  onChange={handleChange}
                  max={new Date().toISOString().split('T')[0]}
                  required
                  className="w-full h-11 px-4 rounded-xl border border-slate-200 bg-white text-sm text-slate-700 placeholder-slate-400 outline-none focus:border-cyan-400 focus:ring-1 focus:ring-cyan-400 transition-colors"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1.5">
                  Gender <span className="text-red-500">*</span>
                </label>
                <div className="relative">
                  <select
                    name="gender"
                    value={formData.gender}
                    onChange={handleChange}
                    required
                    className="w-full h-11 px-4 pr-10 rounded-xl border border-slate-200 bg-white text-sm text-slate-700 outline-none focus:border-cyan-400 focus:ring-1 focus:ring-cyan-400 transition-colors appearance-none"
                  >
                    <option value="" disabled>Select gender</option>
                    <option value="Male">Male</option>
                    <option value="Female">Female</option>
                    <option value="Other">Other</option>
                  </select>
                  <div className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <path d="m6 9 6 6 6-6"/>
                    </svg>
                  </div>
                </div>
              </div>
            </div>

            {/* Mobile Number and Alternate Mobile - Two columns on tablet+ */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1.5">
                  Mobile Number <span className="text-red-500">*</span>
                </label>
                <div className="flex rounded-xl border border-slate-200 bg-white overflow-visible focus-within:border-cyan-400 focus-within:ring-1 focus-within:ring-cyan-400 transition-colors">
                  <DialSelect value={dialCode} onChange={setDialCode} />
                  <input
                    type="tel"
                    name="contact_number"
                    placeholder="9876543210"
                    value={formData.contact_number}
                    onChange={handleChange}
                    maxLength={10}
                    required
                    className="flex-1 min-w-0 h-11 px-3 text-sm text-slate-700 placeholder-slate-400 outline-none bg-transparent rounded-r-xl"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1.5">
                  Alternate Mobile
                </label>
                <div className="flex rounded-xl border border-slate-200 bg-white overflow-visible focus-within:border-cyan-400 focus-within:ring-1 focus-within:ring-cyan-400 transition-colors">
                  <DialSelect value={altDialCode} onChange={setAltDialCode} />
                  <input
                    type="tel"
                    name="alternate_contact_number"
                    placeholder="9876543210"
                    value={formData.alternate_contact_number}
                    onChange={handleChange}
                    maxLength={10}
                    className="flex-1 min-w-0 h-11 px-3 text-sm text-slate-700 placeholder-slate-400 outline-none bg-transparent rounded-r-xl"
                  />
                </div>
              </div>
            </div>

            {/* Email Address */}
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1.5">
                Email Address <span className="text-slate-400 font-normal">(Optional)</span>
              </label>
              <div className="relative">
                <div className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400">
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <rect width="20" height="16" x="2" y="4" rx="2"/>
                    <path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>
                  </svg>
                </div>
                <input
                  type="email"
                  name="email"
                  placeholder="email@example.com"
                  value={formData.email}
                  onChange={handleChange}
                  className={`w-full h-11 pl-10 pr-4 rounded-xl border ${emailError ? 'border-red-400' : 'border-slate-200'} bg-white text-sm text-slate-700 placeholder-slate-400 outline-none focus:border-cyan-400 focus:ring-1 focus:ring-cyan-400 transition-colors`}
                />
              </div>
              {emailError && (
                <p className="mt-1.5 text-xs text-red-600 flex items-center gap-1">
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <circle cx="12" cy="12" r="10"/>
                    <line x1="12" y1="8" x2="12" y2="12"/>
                    <line x1="12" y1="16" x2="12.01" y2="16"/>
                  </svg>
                  {emailError}
                </p>
              )}
            </div>

            {/* Aadhar Number and ABHA ID - Two columns on tablet+ */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1.5">
                  Aadhaar Number <span className="text-red-500">*</span>
                </label>
                <div className="relative">
                  <div className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <rect width="20" height="14" x="2" y="5" rx="2"/>
                      <line x1="2" x2="22" y1="10" y2="10"/>
                    </svg>
                  </div>
                  <input
                    type="text"
                    name="aadhar_number"
                    placeholder="123456789012"
                    value={formData.aadhar_number}
                    onChange={handleChange}
                    maxLength={12}
                    required
                    className="w-full h-11 pl-10 pr-4 rounded-xl border border-slate-200 bg-white text-sm text-slate-700 placeholder-slate-400 outline-none focus:border-cyan-400 focus:ring-1 focus:ring-cyan-400 transition-colors"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1.5">
                  ABHA ID <span className="text-slate-400 font-normal">(Optional)</span>
                </label>
                <div className="relative">
                  <div className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <circle cx="12" cy="12" r="10"/>
                      <path d="M12 6v6l4 2"/>
                    </svg>
                  </div>
                  <input
                    type="text"
                    name="abha_id"
                    placeholder="ABHA ID"
                    value={formData.abha_id}
                    onChange={handleChange}
                    className="w-full h-11 pl-10 pr-4 rounded-xl border border-slate-200 bg-white text-sm text-slate-700 placeholder-slate-400 outline-none focus:border-cyan-400 focus:ring-1 focus:ring-cyan-400 transition-colors"
                  />
                </div>
              </div>
            </div>

            {/* Address */}
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1.5">
                Address <span className="text-red-500">*</span>
              </label>
              <textarea
                name="address"
                placeholder="Enter full address..."
                value={formData.address}
                onChange={handleChange}
                rows={3}
                required
                className="w-full px-4 py-3 rounded-xl border border-slate-200 bg-white text-sm text-slate-700 placeholder-slate-400 outline-none focus:border-cyan-400 focus:ring-1 focus:ring-cyan-400 transition-colors resize-none"
              />
            </div>

            {/* City, State, and Pincode - Three columns */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1.5">
                  City <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  name="city"
                  placeholder="City"
                  value={formData.city}
                  onChange={handleChange}
                  required
                  className="w-full h-11 px-4 rounded-xl border border-slate-200 bg-white text-sm text-slate-700 placeholder-slate-400 outline-none focus:border-cyan-400 focus:ring-1 focus:ring-cyan-400 transition-colors"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1.5">
                  State <span className="text-red-500">*</span>
                </label>
                <div className="relative">
                  <select
                    name="state"
                    value={formData.state}
                    onChange={handleChange}
                    required
                    className="w-full h-11 px-4 pr-10 rounded-xl border border-slate-200 bg-white text-sm text-slate-700 outline-none focus:border-cyan-400 focus:ring-1 focus:ring-cyan-400 transition-colors appearance-none"
                  >
                    <option value="">Select State</option>
                    {INDIAN_STATES.map((state) => (
                      <option key={state} value={state}>
                        {state}
                      </option>
                    ))}
                  </select>
                  <div className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <path d="m6 9 6 6 6-6"/>
                    </svg>
                  </div>
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1.5">
                  Pincode <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  name="pincode"
                  placeholder="Pincode"
                  value={formData.pincode}
                  onChange={handleChange}
                  maxLength={6}
                  required
                  className="w-full h-11 px-4 rounded-xl border border-slate-200 bg-white text-sm text-slate-700 placeholder-slate-400 outline-none focus:border-cyan-400 focus:ring-1 focus:ring-cyan-400 transition-colors"
                />
              </div>
            </div>
          </form>
        </div>

        {/* Footer with Buttons */}
        <div className="flex-shrink-0 px-5 py-4 md:px-6 md:py-5 border-t border-slate-100 bg-slate-50/50 rounded-b-3xl md:rounded-b-2xl">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={onClose}
              className="flex-1 h-11 rounded-xl border border-slate-200 bg-white text-sm font-medium text-slate-600 hover:bg-slate-50 transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              form="patient-form"
              disabled={isSubmitting}
              className="flex-1 h-11 rounded-xl text-sm font-medium text-white transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              style={{
                background: isSubmitting
                  ? "#94a3b8"
                  : "linear-gradient(135deg, #6366F1 0%, #8B5CF6 100%)",
              }}
            >
              {isSubmitting ? "Creating..." : "Save"}
            </button>
          </div>
        </div>
      </div>

      {/* Animation styles */}
      <style>{`
        @keyframes slide-up {
          from {
            transform: translateY(100%);
          }
          to {
            transform: translateY(0);
          }
        }
        .animate-slide-up {
          animation: slide-up 0.3s ease-out;
        }
      `}</style>
    </div>
  );
};

export default AddPatientModal;
