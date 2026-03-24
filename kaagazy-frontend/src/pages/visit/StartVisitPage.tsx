import React from "react";
import { useNavigate } from "react-router-dom";
import Sidebar from "../../components/Sidebar";
import PageContainer from "../../components/PageContainer";
import { DEV_PATIENT_ID as PATIENT_ID, DEV_DOCTOR_ID as DOCTOR_ID } from "../../constants";

const PATIENT = {
  name:   "Rajesh Kumar",
  age:    35,
  gender: "Male",
  dob:    "15 May 1989",
  phone:  "+91 98765 43210",
  id:     "PAT-001",
};

const DOCTOR = {
  name:       "Dr. Arjun Sharma",
  speciality: "General Physician",
  id:         "DOC-001",
};

// ── Icons ─────────────────────────────────────────────────────────────────────
const IcUser = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" /><circle cx="12" cy="7" r="4" />
  </svg>
);
const IcStethoscope = () => (
  <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M4.8 2.3A.3.3 0 1 0 5 2H4a2 2 0 0 0-2 2v5a6 6 0 0 0 6 6 6 6 0 0 0 6-6V4a2 2 0 0 0-2-2h-1a.2.2 0 1 0 .3.3" />
    <path d="M8 15v1a6 6 0 0 0 6 6v0a6 6 0 0 0 6-6v-4" /><circle cx="20" cy="10" r="2" />
  </svg>
);
const IcArrow = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M5 12h14M12 5l7 7-7 7" />
  </svg>
);

// ── Component ─────────────────────────────────────────────────────────────────
const StartVisitPage: React.FC = () => {
  const navigate = useNavigate();

  const handleStartVisit = async () => {
    let doctorId = DOCTOR_ID;
    try {
      const { fetchAuthSession } = await import("aws-amplify/auth");
      const session = await fetchAuthSession();
      const sub = session.tokens?.accessToken?.payload?.sub as string | undefined;
      if (sub) doctorId = sub;
    } catch {
      // fallback
    }
    navigate(`/90sdiagnosis?patient_id=${PATIENT_ID}&doctor_id=${doctorId}`);
  };

  return (
    <div className="min-h-screen bg-[#f5f5f7] flex gap-3 p-3">
      <Sidebar />

      <PageContainer className="flex flex-col items-center justify-center">
        <div className="w-full max-w-lg flex flex-col gap-5">

          {/* Header */}
          <div className="flex items-center gap-3">
            <div className="w-11 h-11 rounded-2xl bg-gradient-to-br from-blue-500 to-sky-400 flex items-center justify-center shadow-sm flex-shrink-0">
              <IcStethoscope />
            </div>
            <div>
              <h1 className="text-[17px] font-bold text-slate-900 leading-tight">Start New Visit</h1>
              <p className="text-xs text-slate-400 mt-0.5">Review patient info and begin the consultation</p>
            </div>
          </div>

          {/* Patient card */}
          <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-5 flex flex-col gap-4">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 rounded-2xl bg-blue-50 flex items-center justify-center flex-shrink-0 text-blue-500">
                <IcUser />
              </div>
              <div>
                <p className="text-base font-bold text-slate-900">{PATIENT.name}</p>
                <p className="text-xs text-slate-400">{PATIENT.id}</p>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              {[
                { label: "Age",    value: `${PATIENT.age} years` },
                { label: "Gender", value: PATIENT.gender },
                { label: "DOB",    value: PATIENT.dob },
                { label: "Phone",  value: PATIENT.phone },
              ].map(({ label, value }) => (
                <div key={label} className="bg-slate-50 rounded-xl px-3 py-2.5">
                  <p className="text-xs text-slate-400 mb-0.5">{label}</p>
                  <p className="text-sm font-semibold text-slate-800">{value}</p>
                </div>
              ))}
            </div>

            {/* IDs (for transparency) */}
            <div className="border-t border-slate-100 pt-3 flex flex-col gap-1">
              <p className="text-[10px] text-slate-400 font-mono">patient_id: {PATIENT_ID}</p>
              <p className="text-[10px] text-slate-400 font-mono">doctor_id:&nbsp; {DOCTOR_ID}</p>
            </div>
          </div>

          {/* Doctor card */}
          <div className="bg-white rounded-2xl border border-slate-100 shadow-sm px-5 py-4 flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-50 flex items-center justify-center flex-shrink-0">
              <svg className="w-5 h-5 text-emerald-600" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" /><polyline points="22 4 12 14.01 9 11.01" />
              </svg>
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-bold text-slate-800">{DOCTOR.name}</p>
              <p className="text-xs text-slate-400">{DOCTOR.speciality} · {DOCTOR.id}</p>
            </div>
            <span className="text-xs font-medium text-emerald-600 bg-emerald-50 border border-emerald-200 rounded-full px-2.5 py-0.5">
              On Duty
            </span>
          </div>

          {/* CTA */}
          <button
            onClick={handleStartVisit}
            className="flex items-center justify-center gap-2 w-full py-3.5 rounded-2xl text-white text-sm font-bold shadow-sm hover:opacity-90 transition-opacity bg-gradient-to-br from-blue-500 to-sky-400"
          >
            <IcStethoscope />
            Start Visit
            <IcArrow />
          </button>

          <p className="text-center text-[11px] text-slate-400">
            This will open the Diagnosis Pad with auto-save enabled.
          </p>
        </div>
      </PageContainer>
    </div>
  );
};

export default StartVisitPage;
