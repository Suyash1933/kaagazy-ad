// src/pages/diagnosis/DiagnosisComplete.tsx
import React from "react";
import { useNavigate } from "react-router-dom";
import Sidebar from "../../components/Sidebar";
import PageContainer from "../../components/PageContainer";

const BLUE_GRADIENT = "bg-gradient-to-br from-blue-500 to-sky-400";

const statusRows = [
  {
    icon: "check",
    title: "Prescription sent to pharmacy",
    sub: "Ready for pickup in 30 mins",
    badge: "Delivered",
    badgeBg: "bg-emerald-50",
    badgeText: "text-emerald-600",
  },
  {
    icon: "check",
    title: "Lab appointment scheduled",
    sub: "Tomorrow at 9:00 AM",
    badge: "Confirmed",
    badgeBg: "bg-indigo-50",
    badgeText: "text-indigo-500",
  },
  {
    icon: "check",
    title: "Patient notified via SMS & Email",
    sub: "Sent 2 minutes ago",
    badge: "Sent",
    badgeBg: "bg-purple-50",
    badgeText: "text-purple-500",
  },
  {
    icon: "calendar",
    title: "Follow-up scheduled",
    sub: "In 7 days",
    badge: "Scheduled",
    badgeBg: "bg-cyan-50",
    badgeText: "text-cyan-600",
  },
];

const DiagnosisComplete: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-[#f5f5f7] flex gap-3 p-3">
      <Sidebar />

      <PageContainer className="overflow-y-auto">
        <div className="flex flex-col items-center px-4 sm:px-10 py-6 sm:py-10 gap-6 w-full">

          {/* ── Header ── */}
          <div className="flex flex-col items-center gap-5 w-full">
            {/* Green checkmark circle */}
            <div className="w-24 h-24 rounded-full bg-emerald-500 flex items-center justify-center shadow-lg">
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none"
                stroke="white" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <polyline points="20 6 9 17 4 12" />
              </svg>
            </div>

            {/* Title */}
            <div className="text-center flex flex-col gap-1.5">
              <h1 className="text-2xl font-bold text-slate-900">Diagnosis Complete!</h1>
              <p className="text-sm text-slate-500">
                All documents have been generated and sent successfully
              </p>
            </div>

            {/* Buttons */}
            <div className="flex flex-col sm:flex-row gap-3 w-full mt-1">
              <button
                onClick={() => navigate("/dashboard")}
                className="w-full flex items-center justify-center gap-2 px-5 py-3 rounded-xl border-2 border-slate-200 text-slate-700 font-semibold text-sm hover:bg-slate-50 transition-colors"
              >
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none"
                  stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
                  <polyline points="9 22 9 12 15 12 15 22" />
                </svg>
                All Appointments / Dashboard
              </button>

              <button
                onClick={() => navigate("/90sdiagnosis")}
                className={`w-full flex items-center justify-center gap-2 px-5 py-3 rounded-xl ${BLUE_GRADIENT} text-white font-semibold text-sm shadow-md hover:opacity-90 transition-opacity`}
              >
                Start Next Consultation
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none"
                  stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                  <line x1="5" y1="12" x2="19" y2="12" />
                  <polyline points="12 5 19 12 12 19" />
                </svg>
              </button>
            </div>
          </div>

          {/* ── Treatment Summary ── */}
          <div className="w-full rounded-2xl border border-slate-100 shadow-sm bg-white overflow-hidden">
            {/* Title */}
            <div className="pt-7 pb-2 flex flex-col items-center gap-1">
              <h2 className="text-xl font-semibold text-slate-800">Treatment Summary</h2>
              <p className="text-sm text-slate-400">for Rajesh Kumar</p>
            </div>

            {/* Three status cards */}
            <div className="flex flex-col sm:flex-row gap-4 px-6 py-5">
              {/* Diagnosis */}
              <div className="flex-1 flex flex-col items-center gap-3 bg-cyan-50 rounded-2xl py-6">
                <div className="w-14 h-14 rounded-2xl bg-cyan-500 flex items-center justify-center shadow">
                  <svg width="26" height="26" viewBox="0 0 24 24" fill="none"
                    stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                    <polyline points="14 2 14 8 20 8" />
                    <line x1="16" y1="13" x2="8" y2="13" />
                    <line x1="16" y1="17" x2="8" y2="17" />
                    <polyline points="10 9 9 9 8 9" />
                  </svg>
                </div>
                <div className="text-center">
                  <p className="text-sm font-medium text-slate-700">Diagnosis</p>
                  <p className="text-xs font-semibold text-cyan-500 mt-0.5">Confirmed</p>
                </div>
              </div>

              {/* Prescription */}
              <div className="flex-1 flex flex-col items-center gap-3 bg-purple-50 rounded-2xl py-6">
                <div className="w-14 h-14 rounded-2xl bg-purple-500 flex items-center justify-center shadow">
                  <svg width="26" height="26" viewBox="0 0 24 24" fill="none"
                    stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M10.5 20H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v7" />
                    <circle cx="17" cy="17" r="3" />
                    <path d="m21 21-1.5-1.5" />
                  </svg>
                </div>
                <div className="text-center">
                  <p className="text-sm font-medium text-slate-700">Prescription</p>
                  <p className="text-xs font-semibold text-purple-500 mt-0.5">Sent</p>
                </div>
              </div>

              {/* Lab Orders */}
              <div className="flex-1 flex flex-col items-center gap-3 bg-green-50 rounded-2xl py-6">
                <div className="w-14 h-14 rounded-2xl bg-green-500 flex items-center justify-center shadow">
                  <svg width="26" height="26" viewBox="0 0 24 24" fill="none"
                    stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M6 2v6l-2 4v4a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2v-4l-2-4V2" />
                    <line x1="6" y1="10" x2="14" y2="10" />
                    <line x1="10" y1="2" x2="10" y2="6" />
                  </svg>
                </div>
                <div className="text-center">
                  <p className="text-sm font-medium text-slate-700">Lab Orders</p>
                  <p className="text-xs font-semibold text-green-600 mt-0.5">Scheduled</p>
                </div>
              </div>
            </div>

            {/* Divider */}
            <div className="mx-6 border-t border-slate-100" />

            {/* Status rows */}
            <div className="flex flex-col px-6 py-3">
              {statusRows.map((row, i) => (
                <div
                  key={i}
                  className={`flex items-center gap-3 py-4 ${i < statusRows.length - 1 ? "border-b border-slate-100" : ""}`}
                >
                  {/* Icon */}
                  {row.icon === "check" ? (
                    <div className="w-7 h-7 rounded-full border-2 border-emerald-500 flex items-center justify-center flex-shrink-0">
                      <svg width="13" height="13" viewBox="0 0 24 24" fill="none"
                        stroke="#10b981" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round">
                        <polyline points="20 6 9 17 4 12" />
                      </svg>
                    </div>
                  ) : (
                    <div className="w-7 h-7 flex items-center justify-center flex-shrink-0">
                      <svg width="20" height="20" viewBox="0 0 24 24" fill="none"
                        stroke="#06b6d4" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                        <rect x="3" y="4" width="18" height="18" rx="2" ry="2" />
                        <line x1="16" y1="2" x2="16" y2="6" />
                        <line x1="8" y1="2" x2="8" y2="6" />
                        <line x1="3" y1="10" x2="21" y2="10" />
                      </svg>
                    </div>
                  )}

                  {/* Text */}
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-semibold text-slate-800">{row.title}</p>
                    <p className="text-xs text-slate-400 mt-0.5">{row.sub}</p>
                  </div>

                  {/* Badge */}
                  <span className={`text-xs font-semibold px-3 py-1 rounded-full ${row.badgeBg} ${row.badgeText}`}>
                    {row.badge}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* ── Action Buttons Grid ── */}
          <div className="w-full grid grid-cols-2 gap-3">
            {/* Download All Documents */}
            <button className="flex flex-col items-center gap-2 py-5 px-4 rounded-2xl border border-slate-200 bg-white hover:bg-slate-50 transition-colors">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none"
                stroke="#3b82f6" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                <polyline points="7 10 12 15 17 10" />
                <line x1="12" y1="15" x2="12" y2="3" />
              </svg>
              <span className="text-sm font-medium text-slate-800">Download All Documents</span>
            </button>

            {/* Email to Patient */}
            <button className="flex flex-col items-center gap-2 py-5 px-4 rounded-2xl border border-slate-200 bg-white hover:bg-slate-50 transition-colors">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none"
                stroke="#6366f1" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" />
                <polyline points="22,6 12,13 2,6" />
              </svg>
              <span className="text-sm font-medium text-slate-800">Email to Patient</span>
            </button>

            {/* Share via WhatsApp */}
            <button className="flex flex-col items-center gap-2 py-5 px-4 rounded-2xl border border-slate-200 bg-white hover:bg-slate-50 transition-colors">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none"
                stroke="#8b5cf6" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <circle cx="18" cy="5" r="3" />
                <circle cx="6" cy="12" r="3" />
                <circle cx="18" cy="19" r="3" />
                <line x1="8.59" y1="13.51" x2="15.42" y2="17.49" />
                <line x1="15.41" y1="6.51" x2="8.59" y2="10.49" />
              </svg>
              <span className="text-sm font-medium text-slate-800">Share via WhatsApp</span>
            </button>
          </div>

          {/* ── What's Next ── */}
          <div className={`w-full rounded-2xl ${BLUE_GRADIENT} px-6 py-5 flex flex-col gap-4`}>
            <div className="flex items-center gap-2">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none"
                stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 3l1.5 4.5H18l-3.75 2.75L15.75 15 12 12.25 8.25 15l1.5-4.75L6 7.5h4.5z" />
              </svg>
              <span className="text-base font-semibold text-white">What's Next?</span>
            </div>
            <ul className="flex flex-col gap-3">
              {[
                "Patient will receive all documents via email and SMS",
                "Prescription is ready for pickup at the pharmacy",
                "Lab appointment reminder will be sent 1 day before",
                "Follow-up appointment scheduled in your calendar",
              ].map((item, i) => (
                <li key={i} className="flex items-start gap-3 text-sm text-white/90">
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none"
                    stroke="white" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"
                    className="mt-0.5 flex-shrink-0">
                    <line x1="5" y1="12" x2="19" y2="12" />
                    <polyline points="12 5 19 12 12 19" />
                  </svg>
                  {item}
                </li>
              ))}
            </ul>
          </div>

          {/* ── Footer note ── */}
          <p className="text-xs text-slate-400 pb-2">
            All documents are automatically saved to patient records
          </p>

        </div>
      </PageContainer>
    </div>
  );
};

export default DiagnosisComplete;
