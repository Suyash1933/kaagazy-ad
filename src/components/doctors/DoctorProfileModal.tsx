import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import type { Doctor } from "../../schemas/doctor.schema";
import EditDoctorModal from "./EditDoctorModal";

interface DoctorProfileModalProps {
  doctor: Doctor;
  onClose: () => void;
}

const DoctorProfileModal: React.FC<DoctorProfileModalProps> = ({ doctor, onClose }) => {
  const navigate = useNavigate();
  const [isEditing, setIsEditing] = useState(false);

  const statusConfig = {
    present: { label: "Present",  pill: "text-green-600 bg-green-50 border-green-200" },
    break:   { label: "Break",    pill: "text-amber-600 bg-amber-50 border-amber-200" },
    leave:   { label: "On Leave", pill: "text-red-500 bg-red-50 border-red-200" },
    off:     { label: "Off Today", pill: "text-slate-500 bg-slate-100 border-slate-200" },
  };

  const status = statusConfig[doctor.status];

  // Avatar deterministic color (same logic as DoctorCard)
  const AVATAR_COLORS = [
    "from-blue-400 to-blue-600",
    "from-emerald-400 to-emerald-600",
    "from-orange-400 to-orange-600",
    "from-indigo-400 to-indigo-600",
    "from-rose-400 to-rose-600",
    "from-amber-400 to-amber-600",
    "from-teal-400 to-teal-600",
    "from-purple-400 to-purple-600",
  ];
  let hash = 0;
  for (let i = 0; i < doctor.userId.length; i++) {
    hash = doctor.userId.charCodeAt(i) + ((hash << 5) - hash);
  }
  const avatarGradient = AVATAR_COLORS[Math.abs(hash) % AVATAR_COLORS.length];
  const initials = `${doctor.firstName.charAt(0)}${doctor.lastName.charAt(0)}`.toUpperCase();

  return (
    <>
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40"
      onClick={onClose}
    >
      <div
        className="bg-white rounded-3xl shadow-2xl w-[600px] mx-4 overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        {/* ── Header ── */}
        <div className="px-6 pt-6 pb-4 flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className={`w-14 h-14 rounded-2xl bg-gradient-to-br ${avatarGradient} flex items-center justify-center text-white text-lg font-bold flex-shrink-0`}>
              {initials}
            </div>
            <div>
              <p className="text-base font-bold text-slate-900">
                Dr. {doctor.firstName} {doctor.lastName}
              </p>
              <p className="text-sm text-slate-500">{doctor.specialty}</p>
              <div className="mt-1.5">
                <span className={`text-xs font-medium border px-2.5 py-0.5 rounded-full ${status.pill}`}>
                  {status.label}
                </span>
              </div>
            </div>
          </div>

          {/* Action buttons */}
          <div className="flex items-center gap-2 flex-shrink-0">
            <button
              onClick={() => { navigate(`/roster?doctorId=${doctor.userId}`); onClose(); }}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-cyan-400 text-cyan-500 text-xs font-medium hover:bg-cyan-50 transition-colors"
            >
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <rect x="3" y="4" width="18" height="18" rx="2" />
                <line x1="16" y1="2" x2="16" y2="6" />
                <line x1="8" y1="2" x2="8" y2="6" />
                <line x1="3" y1="10" x2="21" y2="10" />
              </svg>
              Roster
            </button>
            <button
              onClick={() => setIsEditing(true)}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-cyan-400 text-cyan-500 text-xs font-medium hover:bg-cyan-50 transition-colors"
            >
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
                <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
              </svg>
              Edit
            </button>
          </div>
        </div>

        <div className="px-6 pb-6 flex flex-col gap-4">
          {/* ── Stats ── */}
          <div className="grid grid-cols-3 gap-3">
            <div className="bg-white border border-slate-100 rounded-2xl py-3 flex flex-col items-center gap-1 shadow-sm">
              <p className="text-lg font-bold text-slate-900">{doctor.rating.toFixed(1)}</p>
              <p className="text-xs text-slate-400">Rating</p>
            </div>
            <div className="bg-white border border-slate-100 rounded-2xl py-3 flex flex-col items-center gap-1 shadow-sm">
              <p className="text-lg font-bold text-slate-900">{doctor.totalPatients.toLocaleString()}</p>
              <p className="text-xs text-slate-400">Patients</p>
            </div>
            <div className="bg-white border border-slate-100 rounded-2xl py-3 flex flex-col items-center gap-1 shadow-sm">
              <p className="text-lg font-bold text-slate-900">₹{doctor.consultationFee.toLocaleString()}</p>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                <circle cx="12" cy="12" r="10" />
                <path d="M9 12h6M12 9v6" />
              </svg>
            </div>
          </div>

          {/* ── Today's Patients ── */}
          <div className="bg-cyan-50 rounded-2xl px-4 py-3 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#06b6d4" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <rect x="3" y="4" width="18" height="18" rx="2" />
                <line x1="16" y1="2" x2="16" y2="6" />
                <line x1="8" y1="2" x2="8" y2="6" />
                <line x1="3" y1="10" x2="21" y2="10" />
              </svg>
              <div>
                <p className="text-sm font-semibold text-slate-800">Today's Patients</p>
                <p className="text-xs text-slate-400 mt-0.5">
                  {doctor.todayPatients.completed} completed • {doctor.todayPatients.upcoming} upcoming
                </p>
              </div>
            </div>
            <span className="text-2xl font-bold text-cyan-500">{doctor.todayPatients.total}</span>
          </div>

          {/* ── Details ── */}
          <div className="grid grid-cols-2 gap-4">
            {/* Professional */}
            <div>
              <p className="text-sm font-semibold text-slate-800 mb-3">Professional Details</p>
              <div className="flex flex-col gap-3">
                {/* Qualifications */}
                <div className="flex items-start gap-2">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#06b6d4" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="mt-0.5 flex-shrink-0">
                    <path d="M22 10v6M2 10l10-5 10 5-10 5z"/>
                    <path d="M6 12v5c3 3 9 3 12 0v-5"/>
                  </svg>
                  <div>
                    <p className="text-xs text-slate-400">Qualifications</p>
                    <p className="text-xs text-slate-700 font-medium mt-0.5">{doctor.qualification}</p>
                  </div>
                </div>
                {/* Experience & Schedule */}
                <div className="flex items-start gap-2">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#06b6d4" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="mt-0.5 flex-shrink-0">
                    <circle cx="12" cy="12" r="10"/>
                    <polyline points="12 6 12 12 16 14"/>
                  </svg>
                  <div>
                    <p className="text-xs text-slate-400">Experience & Schedule</p>
                    <p className="text-xs text-slate-700 font-medium mt-0.5">
                      {doctor.experienceYears} years exp • {doctor.scheduleDays}, {doctor.scheduleTime}
                    </p>
                  </div>
                </div>
                {/* Location */}
                {doctor.room && (
                  <div className="flex items-start gap-2">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#06b6d4" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="mt-0.5 flex-shrink-0">
                      <path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/>
                      <circle cx="12" cy="10" r="3"/>
                    </svg>
                    <div>
                      <p className="text-xs text-slate-400">Location</p>
                      <p className="text-xs text-slate-700 font-medium mt-0.5">{doctor.room}</p>
                    </div>
                  </div>
                )}
                {/* Department */}
                <div className="flex items-start gap-2">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#06b6d4" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="mt-0.5 flex-shrink-0">
                    <path d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"/>
                  </svg>
                  <div>
                    <p className="text-xs text-slate-400">Department</p>
                    <p className="text-xs text-slate-700 font-medium mt-0.5">{doctor.department}</p>
                  </div>
                </div>
              </div>
            </div>

            {/* Contact */}
            <div>
              <p className="text-sm font-semibold text-slate-800 mb-3">Contact Information</p>
              <div className="flex flex-col gap-3">
                {doctor.phone && (
                  <div className="flex items-center gap-2">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#06b6d4" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M22 16.92v3a2 2 0 01-2.18 2 19.79 19.79 0 01-8.63-3.07A19.5 19.5 0 013.07 9.81 19.79 19.79 0 01.05 1.18 2 2 0 012 0h3a2 2 0 012 1.72c.127.96.361 1.903.7 2.81a2 2 0 01-.45 2.11L6.09 7.91a16 16 0 006 6l1.27-1.27a2 2 0 012.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0122 14.92z"/>
                    </svg>
                    <span className="text-xs text-slate-700">{doctor.phone}</span>
                  </div>
                )}
                <div className="flex items-center gap-2">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#06b6d4" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/>
                    <polyline points="22,6 12,13 2,6"/>
                  </svg>
                  <span className="text-xs text-slate-700">{doctor.email}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    {/* EditDoctorModal — rendered outside the profile modal so it can layer on top (z-[60]) */}
    <EditDoctorModal
      isOpen={isEditing}
      doctor={doctor}
      onClose={() => setIsEditing(false)}
      onSuccess={() => {
        setIsEditing(false);
        window.dispatchEvent(new Event("doctorUpdated"));
      }}
    />
  </>
  );
};

export default DoctorProfileModal;