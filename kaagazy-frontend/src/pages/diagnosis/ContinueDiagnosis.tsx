import React from "react";
import { useNavigate } from "react-router-dom";
import Sidebar from "../../components/Sidebar";
import PageContainer from "../../components/PageContainer";

// ─── Icons ────────────────────────────────────────────────────────────────────
const IcArrowLeft = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M19 12H5" /><path d="m12 19-7-7 7-7" />
  </svg>
);
const IcPrinter = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M6 9V2h12v7" />
    <path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2" />
    <rect x="6" y="14" width="12" height="8" />
  </svg>
);
const IcDownload = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
    <polyline points="7 10 12 15 17 10" />
    <line x1="12" y1="15" x2="12" y2="3" />
  </svg>
);
const IcClinic = () => (
  <svg className="w-8 h-8 text-white" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
    <rect x="9" y="13" width="6" height="8" />
    <path d="M9 9h.01M12 9h.01M15 9h.01" />
  </svg>
);
const IcDocSection = () => (
  <svg className="w-5 h-5 text-sky-500 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z" />
    <polyline points="14 2 14 8 20 8" />
    <line x1="16" y1="13" x2="8" y2="13" /><line x1="16" y1="17" x2="8" y2="17" />
  </svg>
);
const IcPillSection = () => (
  <svg className="w-5 h-5 text-sky-500 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="m10.5 20.5 10-10a4.95 4.95 0 1 0-7-7l-10 10a4.95 4.95 0 1 0 7 7Z" />
    <path d="m8.5 8.5 7 7" />
  </svg>
);
// Right-panel icons
const IcSend = () => (
  <svg className="w-5 h-5 text-white flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M22 2 11 13" /><path d="M22 2 15 22 11 13 2 9l20-7z" />
  </svg>
);
const IcMail = () => (
  <svg className="w-5 h-5 text-slate-700 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <rect x="2" y="4" width="20" height="16" rx="2" />
    <path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7" />
  </svg>
);
const IcPhone = () => (
  <svg className="w-5 h-5 text-slate-700 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07A19.5 19.5 0 0 1 4.69 13.6a19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 3.6 2.97h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L7.91 10.6a16 16 0 0 0 6 6l.94-.94a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z" />
  </svg>
);
const IcCheckCircle = () => (
  <svg className="w-4 h-4 text-emerald-500 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" /><polyline points="22 4 12 14.01 9 11.01" />
  </svg>
);
const IcCalendarSmall = () => (
  <svg className="w-5 h-5 text-slate-700 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <rect x="3" y="4" width="18" height="18" rx="2" /><path d="M16 2v4M8 2v4M3 10h18" />
  </svg>
);
const IcFileSmall = () => (
  <svg className="w-5 h-5 text-slate-700 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z" />
    <polyline points="14 2 14 8 20 8" />
  </svg>
);

// ─── Constants ────────────────────────────────────────────────────────────────
const BLUE_GRADIENT = "bg-gradient-to-br from-blue-500 to-sky-400";

// ─── Right sidebar panels ─────────────────────────────────────────────────────
const RightSidebar: React.FC = () => (
  <div className="w-80 flex-shrink-0 flex flex-col gap-3 overflow-y-auto">

    {/* Send Prescription */}
    <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-4 flex flex-col gap-2">
      <h3 className="text-[15px] font-bold text-slate-800 mb-1">Send Prescription</h3>

      {/* Send to Pharmacy — filled blue */}
      <button className={`w-full flex items-center gap-3 px-4 py-3.5 rounded-xl text-white hover:opacity-90 transition-opacity ${BLUE_GRADIENT}`}>
        <IcSend />
        <div className="text-left">
          <p className="text-sm font-semibold leading-tight">Send to Pharmacy</p>
          <p className="text-xs opacity-80 mt-0.5">Direct delivery to pharmacy</p>
        </div>
      </button>

      {/* Email to Patient — outlined */}
      <button className="w-full flex items-center gap-3 px-4 py-3.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 transition-colors">
        <IcMail />
        <div className="text-left">
          <p className="text-sm font-semibold text-slate-800 leading-tight">Email to Patient</p>
          <p className="text-xs text-slate-400 mt-0.5">Send via patient email</p>
        </div>
      </button>

      {/* SMS to Patient — outlined */}
      <button className="w-full flex items-center gap-3 px-4 py-3.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 transition-colors">
        <IcPhone />
        <div className="text-left">
          <p className="text-sm font-semibold text-slate-800 leading-tight">SMS to Patient</p>
          <p className="text-xs text-slate-400 mt-0.5">Send download link via SMS</p>
        </div>
      </button>
    </div>

    {/* Summary */}
    <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-4 flex flex-col gap-3">
      <h3 className="text-[15px] font-bold text-slate-800">Summary</h3>

      <div className="flex flex-col gap-0">
        <div className="flex items-center justify-between py-3 border-b border-slate-100">
          <span className="text-sm text-slate-500">Medications</span>
          <span className="w-6 h-6 rounded-full bg-sky-100 flex items-center justify-center text-xs font-bold text-sky-600">1</span>
        </div>
        <div className="flex items-center justify-between py-3">
          <span className="text-sm text-slate-500">Lab Tests</span>
          <span className="w-6 h-6 rounded-full bg-slate-100 flex items-center justify-center text-xs font-bold text-slate-600">2</span>
        </div>
      </div>

      <div className="flex items-center gap-2">
        <IcCheckCircle />
        <span className="text-sm font-semibold text-emerald-600">Ready to send</span>
      </div>
    </div>

    {/* Quick Actions */}
    <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-4 flex flex-col gap-2">
      <h3 className="text-[15px] font-bold text-slate-800 mb-1">Quick Actions</h3>

      <button className="w-full flex items-center gap-3 px-4 py-3.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 transition-colors">
        <IcCalendarSmall />
        <span className="text-sm font-semibold text-slate-800">Schedule Follow-up</span>
      </button>

      <button className="w-full flex items-center gap-3 px-4 py-3.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 transition-colors">
        <IcFileSmall />
        <span className="text-sm font-semibold text-slate-800">Add to Records</span>
      </button>
    </div>

  </div>
);

// ─── ContinueDiagnosis ────────────────────────────────────────────────────────
const ContinueDiagnosis: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-[#f5f5f7] flex gap-3 p-3">
      <Sidebar />

      {/* ── ONE big outer container — everything inside ── */}
      <PageContainer className="min-h-0 flex flex-col overflow-hidden">

        {/* Page header */}
        <div className="px-6 py-5 border-b border-slate-100 flex-shrink-0">
          <div className="flex items-start justify-between">
            <div className="flex flex-col gap-2">
              <button
                onClick={() => navigate(-1)}
                className="flex items-center gap-1.5 text-sm text-slate-500 hover:text-slate-700 transition-colors w-fit"
              >
                <IcArrowLeft />
                Back to Diagnosis
              </button>
              <div>
                <h1 className="text-2xl font-bold text-slate-900 leading-tight">Prescription Review</h1>
                <p className="text-sm text-slate-500 mt-1">Review and send prescription to patient</p>
              </div>
            </div>
            <div className="flex items-center gap-2 pt-7">
              <button className="flex items-center gap-2 px-4 py-2.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-sm font-medium text-slate-700 transition-colors">
                <IcPrinter />
                Print
              </button>
              <button className="flex items-center gap-2 px-4 py-2.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-sm font-medium text-slate-700 transition-colors">
                <IcDownload />
                Download PDF
              </button>
              <button onClick={() => navigate("/diagnosis-complete")} className={`px-8 py-2.5 rounded-xl text-white text-sm font-semibold shadow-sm hover:opacity-90 transition-opacity ${BLUE_GRADIENT}`}>
                Submit
              </button>
            </div>
          </div>
        </div>

        {/* Body: document card + right sidebar */}
        <div className="flex gap-4 flex-1 min-h-0 overflow-hidden px-5 py-4">

          {/* Prescription inner card */}
          <div className="flex-1 overflow-y-auto min-w-0">
            <div className="bg-white rounded-2xl border border-slate-200 shadow-sm px-8 py-8 flex flex-col gap-0">

              {/* Clinic branding */}
              <div className="flex flex-col items-center gap-3 pb-6">
                <div className={`w-20 h-20 rounded-3xl flex items-center justify-center shadow-md ${BLUE_GRADIENT}`}>
                  <IcClinic />
                </div>
                <div className="text-center">
                  <h2 className="text-2xl font-bold text-slate-800">Medical Clinic</h2>
                  <p className="text-sm text-slate-400 mt-1">123 Health Street, Medical District</p>
                  <p className="text-sm text-slate-400">Phone: (555) 123-4567 | Email: clinic@medical.com</p>
                </div>
              </div>

              <hr className="border-slate-200 mb-6" />

              {/* Patient + Doctor info */}
              <div className="grid grid-cols-2 gap-6 mb-6">
                <div className="flex flex-col gap-1">
                  <p className="text-xs text-slate-400 font-medium mb-1">Patient Information</p>
                  <p className="text-lg font-bold text-slate-800">Rajesh Kumar</p>
                  <p className="text-sm text-slate-500">Age: 35 • Male</p>
                  <p className="text-sm text-slate-500">ID: PAT-001</p>
                  <p className="text-sm text-slate-500 mt-2">Date: November 8, 2025</p>
                </div>
                <div className="flex flex-col gap-1">
                  <p className="text-xs text-slate-400 font-medium mb-1">Doctor Information</p>
                  <p className="text-lg font-bold text-slate-800">Dr. Sarah Johnson</p>
                  <p className="text-sm text-slate-500">MD, Internal Medicine</p>
                  <p className="text-sm text-slate-500">Reg: MED-12345</p>
                </div>
              </div>

              <hr className="border-slate-200 mb-6" />

              {/* Diagnosis */}
              <div className="mb-6">
                <div className="flex items-center gap-2 mb-3">
                  <IcDocSection />
                  <h3 className="text-base font-bold text-slate-800">Diagnosis</h3>
                </div>
                <div className="bg-sky-50 border border-sky-100 rounded-2xl px-4 py-3 text-sm text-slate-700">
                  Diagnosis
                </div>
              </div>

              {/* Prescription */}
              <div className="mb-6">
                <div className="flex items-center gap-2 mb-3">
                  <IcPillSection />
                  <h3 className="text-base font-bold text-slate-800">Prescription (R)</h3>
                </div>
                <div className="border border-slate-200 rounded-2xl px-4 py-4 flex items-start gap-4">
                  <div className="w-9 h-9 rounded-full bg-sky-100 flex items-center justify-center flex-shrink-0">
                    <span className="text-sm font-bold text-sky-600">1</span>
                  </div>
                  <div className="flex flex-col gap-1">
                    <p className="text-sm font-bold text-slate-800">Paracetamol - 500mg</p>
                    <p className="text-sm text-slate-500"><span className="text-slate-400">Frequency:</span> 3 times daily</p>
                    <p className="text-sm text-slate-500"><span className="text-slate-400">Duration:</span> 5 days</p>
                    <p className="text-sm text-slate-500"><span className="text-slate-400">Instructions:</span> Take after meals</p>
                  </div>
                </div>
              </div>

              {/* Investigations */}
              <div className="mb-6">
                <h3 className="text-base font-bold text-slate-800 mb-3">Investigations</h3>
                <div className="border border-slate-200 rounded-2xl px-4 py-3 text-sm text-slate-700">
                  CBC, Blood Sugar
                </div>
              </div>

              {/* Advice & Instructions */}
              <div className="mb-6">
                <h3 className="text-base font-bold text-slate-800 mb-3">Advice &amp; Instructions</h3>
                <div className="bg-sky-50 border border-sky-100 rounded-2xl px-4 py-3 text-sm text-slate-700">
                  Rest, hydration, avoid cold beverages
                </div>
              </div>

              <hr className="border-slate-200 mb-5" />

              {/* Footer */}
              <div className="text-center flex flex-col gap-1">
                <p className="text-xs text-slate-400">This is a computer-generated prescription and is valid without signature</p>
                <p className="text-xs text-slate-400">For queries, contact: (555) 123-4567 | clinic@medical.com</p>
              </div>

            </div>
          </div>

          {/* Right sidebar — inside the outer box */}
          <RightSidebar />

        </div>

      </PageContainer>
    </div>
  );
};

export default ContinueDiagnosis;
