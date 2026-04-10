// src/pages/roster/RosterPage.tsx
import React, { useState, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import Sidebar from "../../components/Sidebar";
import PageContainer from "../../components/PageContainer";

// ─── Data ──────────────────────────────────────────────────────────────────────

interface Doctor {
  initials: string;
  name: string;
  specialty: string;
  status: "Present" | "On Leave";
  pts?: number;
  rating: number;
  patients: number;
  fees: string;
  todayCompleted: number;
  todayUpcoming: number;
  qualifications: string;
  experience: string;
  location: string;
  department: string;
  phone: string;
  email: string;
}

const DOCTORS_INITIAL: Doctor[] = [
  { initials: "RK", name: "Dr. Rajesh Kumar",  specialty: "Cardiologist",  status: "Present",  pts: 5,  rating: 4.9, patients: 1240, fees: "₹200", todayCompleted: 4, todayUpcoming: 3, qualifications: "MBBS, MD (Cardiology)", experience: "15 years exp • Mon-Fri, 9 AM - 1 PM", location: "Room 201, 2nd Floor", department: "Cardiology",    phone: "+91 98765 11111", email: "rajesh.kumar@clinic.com" },
  { initials: "PS", name: "Dr. Priya Sharma",  specialty: "Neurologist",   status: "Present",  pts: 9,  rating: 4.8, patients: 870,  fees: "₹180", todayCompleted: 6, todayUpcoming: 2, qualifications: "MBBS, DM (Neurology)",  experience: "12 years exp • Mon-Fri, 9 AM - 1 PM", location: "Room 305, 3rd Floor", department: "Neurology",     phone: "+91 98765 22222", email: "priya.sharma@clinic.com"  },
  { initials: "AP", name: "Dr. Amit Patel",    specialty: "Orthopedic",    status: "On Leave",        rating: 4.7, patients: 980,  fees: "₹120", todayCompleted: 0, todayUpcoming: 0, qualifications: "MBBS, MS (Orthopedics)", experience: "10 years exp • Mon-Fri, 8 AM - 4 PM", location: "Room 102, 1st Floor", department: "Orthopedics",   phone: "+91 98765 43212", email: "amit.patel@clinic.com"    },
  { initials: "SJ", name: "Dr. Sarah Johnson", specialty: "Pediatrician",  status: "Present",  pts: 13, rating: 4.9, patients: 1560, fees: "₹150", todayCompleted: 8, todayUpcoming: 5, qualifications: "MBBS, MD (Pediatrics)", experience: "18 years exp • Mon-Sat, 9 AM - 2 PM", location: "Room 110, 1st Floor", department: "Pediatrics",    phone: "+91 98765 44444", email: "sarah.johnson@clinic.com" },
  { initials: "MA", name: "Dr. Mohammed Ali",  specialty: "Dermatologist", status: "Present",  pts: 5,  rating: 4.6, patients: 740,  fees: "₹160", todayCompleted: 3, todayUpcoming: 4, qualifications: "MBBS, MD (Dermatology)", experience: "8 years exp • Mon-Fri, 10 AM - 5 PM", location: "Room 408, 4th Floor", department: "Dermatology",   phone: "+91 98765 55555", email: "mohammed.ali@clinic.com"  },
];

type ShiftKind = "morning" | "afternoon" | "evening" | "add" | "off";
interface Shift { kind: ShiftKind; time?: string; pts?: number; }
const S = (kind: ShiftKind, time?: string, pts?: number): Shift => ({ kind, time, pts });

const SHIFTS: Record<string, Shift[]> = {
  RK: [ S("morning","9-1",6), S("morning","9-1",7), S("afternoon","2-5",3), S("afternoon","2-5",5), S("evening","6-9",6), S("off"), S("off") ],
  PS: [ S("morning","9-1",3), S("morning","9-1",2), S("afternoon","2-5",4), S("afternoon","2-5",7), S("evening","6-9",9), S("off"), S("off") ],
  AP: [ S("add"),             S("add"),             S("add"),               S("add"),               S("add"),             S("off"), S("off") ],
  SJ: [ S("morning","9-1",6), S("morning","9-1",7), S("afternoon","2-5",9), S("afternoon","2-5",3), S("evening","6-9",7), S("off"), S("off") ],
  MA: [ S("morning","9-1",8), S("morning","9-1",5), S("afternoon","2-5",7), S("afternoon","2-5",6), S("evening","6-9",3), S("off"), S("off") ],
};

const DAYS = [
  { day: "Mon", date: "Dec 9"  }, { day: "Tue", date: "Dec 10" },
  { day: "Wed", date: "Dec 11" }, { day: "Thu", date: "Dec 12" },
  { day: "Fri", date: "Dec 13" }, { day: "Sat", date: "Dec 14" },
  { day: "Sun", date: "Dec 15" },
];

const SHIFT_BG: Record<string, string> = {
  morning:   "bg-gradient-to-br from-orange-400 to-amber-500",
  afternoon: "bg-gradient-to-br from-cyan-400 to-blue-500",
  evening:   "bg-gradient-to-br from-pink-500 to-fuchsia-500",
};

// ─── ShiftCell ─────────────────────────────────────────────────────────────────

const ShiftCell: React.FC<{ shift: Shift }> = ({ shift }) => {
  if (shift.kind === "off") return (
    <div className="flex items-center justify-center h-full py-2">
      <span className="text-xs text-slate-300 font-medium">Off</span>
    </div>
  );
  if (shift.kind === "add") return (
    <div className="flex items-center justify-center py-1.5">
      <button className="w-full py-2.5 rounded-xl border border-slate-200 text-xs text-slate-400 font-medium hover:bg-slate-50 transition-colors">
        + Add
      </button>
    </div>
  );
  return (
    <div className="py-1.5">
      <div className={`rounded-xl ${SHIFT_BG[shift.kind]} px-3 py-2.5`}>
        <div className="flex items-center gap-1 mb-0.5">
          <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
            <circle cx="12" cy="12" r="10" /><polyline points="12 6 12 12 16 14" />
          </svg>
          <span className="text-white text-xs font-semibold">{shift.time}</span>
        </div>
        <span className="text-white/80 text-xs">{shift.pts} pts</span>
      </div>
    </div>
  );
};

// ─── EditDoctorForm ─────────────────────────────────────────────────────────────

const inputCls = "w-full h-9 px-3 rounded-xl border border-slate-200 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-200 focus:border-indigo-400 transition-colors";

interface EditDoctorFormProps {
  doc: Doctor;
  onSave: (updated: Doctor) => void;
  onCancel: () => void;
}

const EditDoctorForm: React.FC<EditDoctorFormProps> = ({ doc, onSave, onCancel }) => {
  const [form, setForm] = useState<Doctor>({ ...doc });

  const set = <K extends keyof Doctor>(key: K, value: Doctor[K]) =>
    setForm((f) => ({ ...f, [key]: value }));

  return (
    <div
      className="fixed inset-0 z-[60] flex items-center justify-center bg-black/40"
      onClick={onCancel}
    >
      <div
        className="bg-white rounded-2xl shadow-2xl w-full max-w-lg mx-4 max-h-[90vh] flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100">
          <div>
            <h2 className="text-base font-semibold text-slate-900">Edit Doctor Profile</h2>
            <p className="text-xs text-slate-500 mt-0.5">{doc.name} — {doc.specialty}</p>
          </div>
          <button
            onClick={onCancel}
            className="p-2 rounded-xl text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M18 6 6 18"/><path d="m6 6 12 12"/>
            </svg>
          </button>
        </div>

        {/* Body */}
        <div className="overflow-y-auto flex-1 px-6 py-4 flex flex-col gap-3">
          <div className="grid grid-cols-2 gap-3">
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-slate-600">Name</label>
              <input
                className={inputCls}
                value={form.name}
                onChange={(e) => set("name", e.target.value)}
                placeholder="Dr. Rajesh Kumar"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-slate-600">Specialty</label>
              <input
                className={inputCls}
                value={form.specialty}
                onChange={(e) => set("specialty", e.target.value)}
                placeholder="Cardiologist"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-slate-600">Department</label>
              <input
                className={inputCls}
                value={form.department}
                onChange={(e) => set("department", e.target.value)}
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-slate-600">Qualifications</label>
              <input
                className={inputCls}
                value={form.qualifications}
                onChange={(e) => set("qualifications", e.target.value)}
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-slate-600">Experience & Schedule</label>
              <input
                className={inputCls}
                value={form.experience}
                onChange={(e) => set("experience", e.target.value)}
                placeholder="10 years exp • Mon-Fri, 9 AM - 5 PM"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-slate-600">Location / Room</label>
              <input
                className={inputCls}
                value={form.location}
                onChange={(e) => set("location", e.target.value)}
                placeholder="Room 201, 2nd Floor"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-slate-600">Phone</label>
              <input
                className={inputCls}
                value={form.phone}
                onChange={(e) => set("phone", e.target.value)}
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-slate-600">Email</label>
              <input
                className={inputCls + " bg-slate-50 text-slate-400 cursor-not-allowed"}
                value={form.email}
                disabled
                title="Email cannot be changed"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-slate-600">Consultation Fees</label>
              <input
                className={inputCls}
                value={form.fees}
                onChange={(e) => set("fees", e.target.value)}
                placeholder="₹200"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-slate-600">Status</label>
              <select
                className={inputCls + " cursor-pointer"}
                value={form.status}
                onChange={(e) => set("status", e.target.value as Doctor["status"])}
              >
                <option value="Present">Present</option>
                <option value="On Leave">On Leave</option>
              </select>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 px-6 py-4 border-t border-slate-100">
          <button
            onClick={onCancel}
            className="px-4 py-2 text-sm font-medium rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-50 transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={() => onSave(form)}
            className="px-5 py-2 text-sm font-medium rounded-xl bg-indigo-600 text-white hover:bg-indigo-700 transition-colors"
          >
            Save Changes
          </button>
        </div>
      </div>
    </div>
  );
};

// ─── DoctorModal ───────────────────────────────────────────────────────────────

interface DoctorModalProps {
  doc: Doctor;
  onClose: () => void;
  onEdit: (updated: Doctor) => void;
}

const DoctorModal: React.FC<DoctorModalProps> = ({ doc, onClose, onEdit }) => {
  const [isEditing, setIsEditing] = useState(false);

  return (
    <>
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40" onClick={onClose}>
        <div className="bg-white rounded-3xl shadow-2xl w-[600px] mx-4 overflow-hidden" onClick={(e) => e.stopPropagation()}>
          <div className="px-6 pt-6 pb-4 flex items-start justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-cyan-400 to-blue-500 flex items-center justify-center text-white text-lg font-bold flex-shrink-0">
                {doc.initials}
              </div>
              <div>
                <p className="text-base font-bold text-slate-900">{doc.name}</p>
                <p className="text-sm text-slate-500">{doc.specialty}</p>
                <div className="mt-1.5">
                  {doc.status === "Present"
                    ? <span className="text-xs font-medium text-green-600 bg-green-50 border border-green-200 px-2 py-0.5 rounded-full">Present</span>
                    : <span className="text-xs font-medium text-red-500 bg-red-50 border border-red-200 px-2.5 py-0.5 rounded-full">On Leave</span>
                  }
                </div>
              </div>
            </div>
            <div className="flex items-center gap-2 flex-shrink-0">
              <button
                onClick={() => setIsEditing(true)}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-cyan-400 text-cyan-500 text-xs font-medium hover:bg-cyan-50 transition-colors"
              >
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" /><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
                </svg>
                Edit
              </button>
            </div>
          </div>
          <div className="px-6 pb-6 flex flex-col gap-4">
            <div className="grid grid-cols-3 gap-3">
              {[
                { value: doc.rating.toString(), label: "Rating" },
                { value: doc.patients.toString(), label: "Patients" },
                { value: doc.fees, label: "Fees" },
              ].map((stat) => (
                <div key={stat.label} className="bg-white border border-slate-100 rounded-2xl py-3 flex flex-col items-center gap-1 shadow-sm">
                  <p className="text-lg font-bold text-slate-900">{stat.value}</p>
                  <p className="text-xs text-slate-400">{stat.label}</p>
                </div>
              ))}
            </div>
            <div className="bg-cyan-50 rounded-2xl px-4 py-3 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#06b6d4" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <rect x="3" y="4" width="18" height="18" rx="2" /><line x1="16" y1="2" x2="16" y2="6" /><line x1="8" y1="2" x2="8" y2="6" /><line x1="3" y1="10" x2="21" y2="10" />
                </svg>
                <div>
                  <p className="text-sm font-semibold text-slate-800">Today's Patients</p>
                  <p className="text-xs text-slate-400 mt-0.5">{doc.todayCompleted} completed • {doc.todayUpcoming} upcoming</p>
                </div>
              </div>
              <span className="text-2xl font-bold text-cyan-500">{doc.todayCompleted + doc.todayUpcoming}</span>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-sm font-semibold text-slate-800 mb-3">Professional Details</p>
                <div className="flex flex-col gap-3">
                  {[
                    { icon: "M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z", label: "Qualifications", value: doc.qualifications },
                    { icon: "M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z", label: "Experience & Schedule", value: doc.experience },
                    { icon: "M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z M15 11a3 3 0 11-6 0 3 3 0 016 0z", label: "Location", value: doc.location },
                    { icon: "M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z", label: "Department", value: doc.department },
                  ].map((item) => (
                    <div key={item.label} className="flex items-start gap-2">
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#06b6d4" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="mt-0.5 flex-shrink-0">
                        <path d={item.icon} />
                      </svg>
                      <div>
                        <p className="text-xs text-slate-400">{item.label}</p>
                        <p className="text-xs text-slate-700 font-medium mt-0.5">{item.value}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
              <div>
                <p className="text-sm font-semibold text-slate-800 mb-3">Contact Information</p>
                <div className="flex flex-col gap-3">
                  <div className="flex items-center gap-2">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#06b6d4" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M22 16.92v3a2 2 0 01-2.18 2 19.79 19.79 0 01-8.63-3.07A19.5 19.5 0 013.07 9.81 19.79 19.79 0 01.05 1.18 2 2 0 012 0h3a2 2 0 012 1.72c.127.96.361 1.903.7 2.81a2 2 0 01-.45 2.11L6.09 7.91a16 16 0 006 6l1.27-1.27a2 2 0 012.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0122 14.92z" />
                    </svg>
                    <span className="text-xs text-slate-700">{doc.phone}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#06b6d4" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" /><polyline points="22,6 12,13 2,6" />
                    </svg>
                    <span className="text-xs text-slate-700">{doc.email}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Edit form renders on top of the profile modal */}
      {isEditing && (
        <EditDoctorForm
          doc={doc}
          onSave={(updated) => { onEdit(updated); setIsEditing(false); }}
          onCancel={() => setIsEditing(false)}
        />
      )}
    </>
  );
};

// ─── RosterPage ────────────────────────────────────────────────────────────────

const RosterPage: React.FC = () => {
  const [doctors, setDoctors] = useState<Doctor[]>(DOCTORS_INITIAL);
  const [modalDoctor, setModalDoctor] = useState<Doctor | null>(null);
  const [searchParams] = useSearchParams();
  const focusDoctorId = searchParams.get("doctorId");
  const [highlightedInitials, setHighlightedInitials] = useState<string | null>(null);

  useEffect(() => {
    if (!focusDoctorId) { setHighlightedInitials(null); return; }
    const found = doctors.find(
      (d) => d.initials.toLowerCase() === focusDoctorId.toLowerCase()
    );
    if (found) setHighlightedInitials(found.initials);
  }, [focusDoctorId, doctors]);

  const handleEdit = (updated: Doctor) => {
    setDoctors((prev) => prev.map((d) => d.initials === updated.initials ? updated : d));
    setModalDoctor(updated);
  };

  return (
    <div className="flex min-h-screen bg-[#f5f5f7]">
      {modalDoctor && (
        <DoctorModal
          doc={modalDoctor}
          onClose={() => setModalDoctor(null)}
          onEdit={handleEdit}
        />
      )}
      <Sidebar />

      <div className="flex-1 lg:pl-[72px] p-4 flex min-h-screen">
        <PageContainer className="flex overflow-hidden">

          {/* ── Left: Doctor List ── */}
          <div className="w-[280px] flex-shrink-0 border-r border-slate-100 flex flex-col relative">
            <div className="px-4 py-4 flex items-center justify-between flex-shrink-0">
              <h2 className="text-sm font-semibold text-slate-800">Doctors ({doctors.length})</h2>
              <button className="w-7 h-7 flex items-center justify-center rounded-lg hover:bg-slate-100 text-slate-500 transition-colors">
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <circle cx="12" cy="12" r="3" />
                  <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" />
                </svg>
              </button>
            </div>

            <button className="absolute -right-3.5 top-3.5 z-10 w-7 h-7 rounded-full bg-white border border-slate-200 shadow-sm flex items-center justify-center text-slate-500 text-base font-light hover:bg-slate-50 transition-colors">
              +
            </button>

            <div className="flex-1 overflow-y-auto px-3 pb-3 flex flex-col gap-2">
              {doctors.map((doc) => {
                const isActive = modalDoctor?.initials === doc.initials;
                const isHighlighted = highlightedInitials === doc.initials;
                return (
                  <button
                    key={doc.initials}
                    onClick={() => setModalDoctor(doc)}
                    className={`w-full flex items-center gap-3 px-3 py-3 rounded-2xl border text-left transition-all ${
                      isActive
                        ? "bg-blue-50 border-l-4 border-cyan-400"
                        : isHighlighted
                        ? "bg-cyan-50 border-l-4 border-cyan-300 ring-1 ring-cyan-200"
                        : "bg-white border-slate-100 hover:bg-blue-50"
                    }`}
                  >
                    <div className={`w-10 h-10 rounded-full bg-gradient-to-br from-cyan-400 to-blue-500 flex items-center justify-center text-white text-sm font-bold flex-shrink-0 ${isHighlighted ? "ring-2 ring-cyan-400" : ""}`}>
                      {doc.initials}
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-semibold text-slate-800 truncate">{doc.name}</p>
                      <p className="text-xs text-slate-400 mt-0.5">{doc.specialty}</p>
                      <div className="flex items-center gap-2 mt-1.5">
                        {doc.status === "Present"
                          ? <span className="text-xs font-medium text-green-600 bg-green-50 border border-green-200 px-2 py-0.5 rounded-full">Present</span>
                          : <span className="text-xs font-medium text-red-500 bg-red-50 border border-red-200 px-2 py-0.5 rounded-full">On Leave</span>
                        }
                        {doc.pts !== undefined && <span className="text-xs text-slate-400">{doc.pts} pts</span>}
                      </div>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* ── Right: Calendar ── */}
          <div className="flex-1 flex flex-col overflow-hidden">
            <div className="px-6 py-4 flex items-center justify-between border-b border-slate-100 flex-shrink-0">
              <div className="flex items-center gap-2">
                <button className="w-7 h-7 flex items-center justify-center rounded-full hover:bg-slate-100 text-slate-500 transition-colors">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <polyline points="15 18 9 12 15 6" />
                  </svg>
                </button>
                <div>
                  <h2 className="text-base font-semibold text-slate-800">December 2024</h2>
                  <p className="text-xs text-slate-400">Week 50 • Dec 9-15</p>
                </div>
                <button className="w-7 h-7 flex items-center justify-center rounded-full hover:bg-slate-100 text-slate-500 transition-colors">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <polyline points="9 18 15 12 9 6" />
                  </svg>
                </button>
              </div>
              <button className="flex items-center gap-2 px-4 py-2 rounded-xl border border-cyan-400 text-cyan-500 text-sm font-medium hover:bg-cyan-50 transition-colors">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <rect x="3" y="4" width="18" height="18" rx="2" />
                  <line x1="16" y1="2" x2="16" y2="6" />
                  <line x1="8" y1="2" x2="8" y2="6" />
                  <line x1="3" y1="10" x2="21" y2="10" />
                </svg>
                Today
              </button>
            </div>

            <div className="flex-1 overflow-auto">
              <table className="w-full border-collapse">
                <thead>
                  <tr className="border-b border-slate-100 bg-slate-50">
                    <th className="w-36 px-4 py-3 text-left text-xs font-semibold text-slate-500">Doctor</th>
                    {DAYS.map((d) => {
                      const isWeekend = d.day === "Sat" || d.day === "Sun";
                      return (
                        <th key={d.day} className="px-2 py-3 text-center">
                          <div className={`text-sm font-semibold ${isWeekend ? "text-slate-300" : "text-slate-600"}`}>{d.day}</div>
                          <div className={`text-xs mt-0.5 ${isWeekend ? "text-slate-300" : "text-slate-400"}`}>{d.date}</div>
                        </th>
                      );
                    })}
                  </tr>
                </thead>
                <tbody>
                  {doctors.map((doc) => {
                    const isHighlighted = highlightedInitials === doc.initials;
                    return (
                      <tr key={doc.initials} className={`border-b border-slate-100 transition-colors ${isHighlighted ? "bg-cyan-50/50" : ""}`}>
                        <td className="px-4 py-2 w-36">
                          <div className="flex items-center gap-2">
                            <div className={`w-8 h-8 rounded-full bg-gradient-to-br from-cyan-400 to-blue-500 flex items-center justify-center text-white text-xs font-bold flex-shrink-0 ${isHighlighted ? "ring-2 ring-cyan-400" : ""}`}>
                              {doc.initials}
                            </div>
                            <div className="min-w-0">
                              <p className="text-xs font-semibold text-slate-700 truncate">{doc.name.replace("Dr. ", "").split(" ")[0]}</p>
                              <p className="text-xs text-slate-400 truncate">{doc.specialty}</p>
                            </div>
                          </div>
                        </td>
                        {SHIFTS[doc.initials].map((shift, i) => (
                          <td key={i} className="px-1"><ShiftCell shift={shift} /></td>
                        ))}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

        </PageContainer>
      </div>
    </div>
  );
};

export default RosterPage;
