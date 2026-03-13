import React, { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import Sidebar from "../../components/Sidebar";
import PageContainer from "../../components/PageContainer";

// ─── Types ────────────────────────────────────────────────────────────────────
interface SoapNote {
  chiefComplaint: string;
  hpi: string;
  ros: string;
  physicalExam: string;
  labResults: string;
  primaryDx: string;
  differentialDx: string;
  clinicalImpression: string;
  medications: string;
  procedures: string;
  followUp: string;
  patientEducation: string;
  referrals: string;
}

type VitalStatus = "normal" | "warning" | "critical";

interface VitalSign {
  label: string;
  value: string;
  unit: string;
  status: VitalStatus;
}

interface SectionTheme {
  /** Tailwind classes for the letter avatar background */
  avatarBg: string;
  /** Tailwind classes for the accent/primary field (bg + border) */
  accentField: string;
  /** Focus ring color for accent field */
  accentRing: string;
  /** Tailwind classes for the vitals card background (O section only) */
  vitalCardBg?: string;
  /** Dot color for vital status indicator */
  statusDot?: Record<VitalStatus, string>;
}

// ─── Section themes — one per SOAP letter ────────────────────────────────────
const THEMES: Record<"S" | "O" | "A" | "P", SectionTheme> = {
  S: {
    avatarBg: "bg-gradient-to-br from-cyan-400 to-blue-500",
    accentField: "bg-blue-50 border-blue-200",
    accentRing: "focus:ring-blue-300 focus:border-blue-400",
  },
  O: {
    avatarBg: "bg-gradient-to-br from-emerald-400 to-green-600",
    accentField: "bg-green-50 border-green-200",
    accentRing: "focus:ring-green-300 focus:border-green-400",
    vitalCardBg: "bg-green-50 border-green-100",
    statusDot: {
      normal: "bg-green-400",
      warning: "bg-yellow-400",
      critical: "bg-red-400",
    },
  },
  A: {
    avatarBg: "bg-gradient-to-br from-amber-400 to-orange-500",
    accentField: "bg-amber-50 border-amber-200",
    accentRing: "focus:ring-amber-300 focus:border-amber-400",
  },
  P: {
    avatarBg: "bg-gradient-to-br from-violet-400 to-purple-600",
    accentField: "bg-purple-50 border-purple-200",
    accentRing: "focus:ring-purple-300 focus:border-purple-400",
  },
};

// ─── Mock data ────────────────────────────────────────────────────────────────
const MOCK_VITALS: VitalSign[] = [
  { label: "Blood Pressure", value: "128/82", unit: "mmHg", status: "normal" },
  { label: "Heart Rate", value: "88", unit: "bpm", status: "normal" },
  { label: "Temperature", value: "37.8", unit: "°C", status: "warning" },
  { label: "Respiratory Rate", value: "16", unit: "/min", status: "normal" },
  { label: "Oxygen Saturation", value: "98", unit: "%", status: "normal" },
  { label: "Weight", value: "72.5", unit: "kg", status: "normal" },
  { label: "Height", value: "175", unit: "cm", status: "normal" },
];

const ALLERGIES = ["Penicillin", "Sulfa"];

const INITIAL_SOAP: SoapNote = {
  chiefComplaint: "",
  hpi: "",
  ros: "",
  physicalExam: "",
  labResults: "",
  primaryDx: "",
  differentialDx: "",
  clinicalImpression: "",
  medications: "",
  procedures: "",
  followUp: "",
  patientEducation: "",
  referrals: "",
};


// ─── Field ────────────────────────────────────────────────────────────────────
/**
 * Base field component. Pass `accent` + `theme` to colour the first/key field
 * in each section differently. All other fields use a plain white style.
 */
const Field: React.FC<{
  label: string;
  value: string;
  onChange: (v: string) => void;
  multiline?: boolean;
  rows?: number;
  accent?: boolean;
  theme?: SectionTheme;
}> = ({ label, value, onChange, multiline = true, rows = 3, accent = false, theme }) => {
  const baseInput =
    "w-full rounded-lg border px-3 py-2.5 text-sm text-text outline-none focus:ring-1 transition resize-none";
  const accentStyle =
    accent && theme
      ? `${theme.accentField} ${theme.accentRing}`
      : "bg-white border-slate-200 focus:border-brand focus:ring-brand";

  return (
    <div className="flex flex-col gap-1 mb-3 last:mb-0">
      <label className="text-sm text-slate-500">{label}</label>
      {multiline ? (
        <textarea
          rows={rows}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className={`${baseInput} ${accentStyle}`}
        />
      ) : (
        <input
          type="text"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className={`${baseInput} ${accentStyle}`}
        />
      )}
    </div>
  );
};

// ─── SectionHeader ────────────────────────────────────────────────────────────
const SectionHeader: React.FC<{
  letter: string;
  theme: SectionTheme;
  title: string;
  subtitle: string;
}> = ({ letter, theme, title, subtitle }) => (
  <div className="flex items-start gap-3 mb-5">
    <div
      className={`w-9 h-9 rounded-full flex items-center justify-center text-white font-bold text-sm flex-shrink-0 ${theme.avatarBg}`}
    >
      {letter}
    </div>
    <div>
      <h2 className="text-base font-semibold text-text">{title}</h2>
      <p className="text-sm text-slate-500">{subtitle}</p>
    </div>
  </div>
);

// ─── VitalCard ────────────────────────────────────────────────────────────────
const VitalCard: React.FC<{ vital: VitalSign }> = ({ vital }) => {
  const dots: Record<VitalStatus, string> = {
    normal: "bg-green-400",
    warning: "bg-yellow-400",
    critical: "bg-red-400",
  };
  const valueColors: Record<VitalStatus, string> = {
    normal: "text-green-700",
    warning: "text-yellow-700",
    critical: "text-red-700",
  };
  return (
    <div className="bg-green-50 rounded-xl p-3 border border-green-100">
      <div className="flex items-center gap-1.5 mb-1.5">
        <span className={`w-2 h-2 rounded-full flex-shrink-0 ${dots[vital.status]}`} />
        <span className="text-xs text-slate-500 leading-tight">{vital.label}</span>
      </div>
      <span className={`text-lg font-semibold ${valueColors[vital.status]}`}>
        {vital.value}
      </span>
      <span className="text-xs text-slate-400 ml-1">{vital.unit}</span>
    </div>
  );
};

// ─── SoapDiagnosisPad ─────────────────────────────────────────────────────────
const SoapDiagnosisPad: React.FC = () => {
  const navigate = useNavigate();
  const [soap, setSoap] = useState<SoapNote>(() => {
    try {
      const saved = localStorage.getItem("soap_draft");
      return saved ? (JSON.parse(saved) as SoapNote) : INITIAL_SOAP;
    } catch {
      return INITIAL_SOAP;
    }
  });
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [lastSaved, setLastSaved] = useState<Date | null>(null);
  const [isSaving, setIsSaving] = useState(false);


  // Online / offline
  useEffect(() => {
    const on = () => setIsOnline(true);
    const off = () => setIsOnline(false);
    window.addEventListener("online", on);
    window.addEventListener("offline", off);
    return () => {
      window.removeEventListener("online", on);
      window.removeEventListener("offline", off);
    };
  }, []);

  // Save draft — works offline via localStorage, no API call
  const saveDraft = useCallback(() => {
    setIsSaving(true);
    localStorage.setItem("soap_draft", JSON.stringify(soap));
    setTimeout(() => {
      setIsSaving(false);
      setLastSaved(new Date());
    }, 400);
  }, [soap]);

  // Autosave every 60 s
  useEffect(() => {
    const id = setInterval(saveDraft, 60_000);
    return () => clearInterval(id);
  }, [saveDraft]);

  const set = (key: keyof SoapNote) => (val: string) =>
    setSoap((prev) => ({ ...prev, [key]: val }));

  const savedTime = lastSaved?.toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });

  return (
    <div className="min-h-screen bg-[#f5f5f7] flex gap-3 p-3">
      <Sidebar />
      <PageContainer className="flex flex-col overflow-hidden min-h-0">
      {/* ── Header ── */}
      <header className="bg-white border-b border-border flex items-center gap-3 px-5 py-3 flex-shrink-0">
        <button className="w-8 h-8 flex items-center justify-center rounded-full bg-slate-100 hover:bg-slate-200 transition text-slate-500 flex-shrink-0">
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
        </button>

        {/* Title + badge */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="text-sm font-semibold text-text truncate">SOAP Note – Draft</span>
            {/* Gradient AI Generated badge */}
            <span className="flex items-center gap-1 text-xs text-white font-medium px-2.5 py-0.5 rounded-full flex-shrink-0"
              style={{ background: "linear-gradient(135deg, #f472b6, #a855f7)" }}>
              ✦ AI Generated
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-0.5">Auto-generated from consultation recording</p>
        </div>

        {/* Offline indicator */}
        {!isOnline && (
          <span className="text-xs bg-yellow-500 text-black px-2 py-0.5 rounded-full font-medium flex-shrink-0">
            Offline
          </span>
        )}

        {/* Edit Note */}
        <button className="flex items-center gap-1.5 text-xs border border-slate-200 text-slate-600 px-3 py-1.5 rounded-lg hover:bg-slate-50 transition flex-shrink-0">
          <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.232 5.232l3.536 3.536M9 13l6.5-6.5a2 2 0 012.828 2.828L11.828 15.828a4 4 0 01-1.414.94l-3 1 1-3a4 4 0 01.94-1.414z" />
          </svg>
          Edit Note
        </button>

        {/* Save Draft */}
        <button
          onClick={saveDraft}
          disabled={isSaving}
          className="flex items-center gap-1.5 text-xs text-white px-3 py-1.5 rounded-lg disabled:opacity-50 transition flex-shrink-0"
          style={{ background: "linear-gradient(135deg, #22d3ee, #3b82f6)" }}
        >
          <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-3m-1 4l-3 3m0 0l-3-3m3 3V4" />
          </svg>
          {isSaving ? "Saving…" : "Save Draft"}
        </button>

        <button className="p-1.5 hover:bg-slate-100 rounded-lg text-slate-400 transition flex-shrink-0">
          <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24">
            <circle cx="5" cy="12" r="1.5" /><circle cx="12" cy="12" r="1.5" /><circle cx="19" cy="12" r="1.5" />
          </svg>
        </button>
      </header>

      {/* ── Patient info ── */}
      <div className="bg-white border-b border-border px-6 py-4 flex items-center gap-4 flex-shrink-0">
        {/* Avatar */}
        <div className="w-11 h-11 rounded-full bg-gradient-to-br from-cyan-400 to-blue-500 flex items-center justify-center text-white flex-shrink-0">
          <svg viewBox="0 0 24 24" className="w-5 h-5 fill-white" aria-hidden="true">
            <circle cx="12" cy="8" r="4" />
            <path d="M4 20c0-4 3.6-7 8-7s8 3 8 7" />
          </svg>
        </div>

        {/* Name + demographics */}
        <div className="flex-1 min-w-0">
          <div className="text-sm font-semibold text-text">Rajesh Kumar</div>
          <div className="text-xs text-slate-500 leading-relaxed">
            ID: PT-2024-001 • 42 years •<br />Male
          </div>
          {ALLERGIES.length > 0 && (
            <span className="inline-flex items-center gap-1 mt-1.5 text-xs font-medium text-red-600 bg-red-50 border border-red-200 px-2 py-0.5 rounded-full">
              <svg className="w-3 h-3" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
                <line x1="12" y1="9" x2="12" y2="13" /><line x1="12" y1="17" x2="12.01" y2="17" />
              </svg>
              Allergies: {ALLERGIES.join(", ")}
            </span>
          )}
        </div>

        {/* Visit metadata — date / time / doctor with icons */}
        <div className="flex items-center gap-5 text-xs text-slate-500 flex-shrink-0">
          <span className="flex items-center gap-1.5">
            {/* Calendar */}
            <svg className="w-3.5 h-3.5 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <rect x="3" y="4" width="18" height="18" rx="2" strokeWidth={1.8} />
              <path strokeWidth={1.8} d="M16 2v4M8 2v4M3 10h18" />
            </svg>
            {new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" })}
          </span>
          <span className="flex items-center gap-1.5">
            {/* Clock */}
            <svg className="w-3.5 h-3.5 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <circle cx="12" cy="12" r="9" strokeWidth={1.8} />
              <path strokeWidth={1.8} strokeLinecap="round" d="M12 7v5l3 3" />
            </svg>
            {new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
          </span>
          <span className="flex items-center gap-1.5">
            {/* Activity/pulse — universal healthcare icon */}
            <svg className="w-3.5 h-3.5 text-slate-400" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
              <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
            </svg>
            Dr. Priya Sharma
          </span>
        </div>
      </div>


      {/* ── SOAP Content ── */}
      <div className="flex-1 overflow-y-auto">
        <div className="px-6 py-5 space-y-5 pb-8">

          {/* S – Subjective */}
          <div className="bg-white rounded-2xl shadow-card p-6">
            <SectionHeader
              letter="S"
              theme={THEMES.S}
              title="Subjective"
              subtitle="Patient's reported symptoms and history"
            />
            <Field
              label="Chief Complaint"
              value={soap.chiefComplaint}
              onChange={set("chiefComplaint")}
              multiline={false}
              accent
              theme={THEMES.S}
            />
            <Field
              label="History of Present Illness (HPI)"
              value={soap.hpi}
              onChange={set("hpi")}
              rows={4}
            />
            <Field
              label="Review of Systems (ROS)"
              value={soap.ros}
              onChange={set("ros")}
              rows={3}
            />
          </div>

          {/* O – Objective */}
          <div className="bg-white rounded-2xl shadow-card p-6">
            <SectionHeader
              letter="O"
              theme={THEMES.O}
              title="Objective"
              subtitle="Clinical findings and measurements"
            />
            <p className="text-sm text-slate-500 mb-2">Vital Signs</p>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 mb-5">
              {MOCK_VITALS.map((v) => (
                <VitalCard key={v.label} vital={v} />
              ))}
            </div>
            <Field
              label="Physical Examination"
              value={soap.physicalExam}
              onChange={set("physicalExam")}
              rows={4}
              accent
              theme={THEMES.O}
            />
            <Field
              label="Lab Results & Diagnostics"
              value={soap.labResults}
              onChange={set("labResults")}
              rows={3}
            />
          </div>

          {/* A – Assessment */}
          <div className="bg-white rounded-2xl shadow-card p-6">
            <SectionHeader
              letter="A"
              theme={THEMES.A}
              title="Assessment"
              subtitle="Clinical diagnosis and interpretation"
            />
            <Field
              label="Primary Diagnosis"
              value={soap.primaryDx}
              onChange={set("primaryDx")}
              multiline={false}
              accent
              theme={THEMES.A}
            />
            <Field
              label="Differential Diagnosis"
              value={soap.differentialDx}
              onChange={set("differentialDx")}
              rows={3}
            />
            <Field
              label="Clinical Impression"
              value={soap.clinicalImpression}
              onChange={set("clinicalImpression")}
              rows={3}
            />
          </div>

          {/* P – Plan */}
          <div className="bg-white rounded-2xl shadow-card p-6">
            <SectionHeader
              letter="P"
              theme={THEMES.P}
              title="Plan"
              subtitle="Treatment and management plan"
            />
            <Field
              label="Medications Prescribed"
              value={soap.medications}
              onChange={set("medications")}
              rows={4}
              accent
              theme={THEMES.P}
            />
            <Field
              label="Procedures & Tests Ordered"
              value={soap.procedures}
              onChange={set("procedures")}
              rows={3}
            />
            <Field
              label="Follow-up Instructions"
              value={soap.followUp}
              onChange={set("followUp")}
              rows={2}
            />
            <Field
              label="Patient Education"
              value={soap.patientEducation}
              onChange={set("patientEducation")}
              rows={2}
            />
            <Field
              label="Referrals"
              value={soap.referrals}
              onChange={set("referrals")}
              rows={2}
            />
          </div>

        </div>
      </div>

      {/* ── Footer ── */}
      <footer className="bg-white border-t border-slate-100 px-4 sm:px-6 py-4 flex-shrink-0">
        <div className="bg-white px-5 py-4 flex items-center justify-between gap-4">
          {/* AI Scribe notice */}
          <div className="flex items-center gap-2.5 min-w-0">
            {/* Sparkles icon */}
            <svg className="w-5 h-5 text-slate-400 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={1.6} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
              <path d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 0 0-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 0 0 3.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 0 0 3.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 0 0-3.09 3.09z" />
              <path d="M18.259 8.715L18 9.75l-.259-1.035a3.375 3.375 0 0 0-2.455-2.456L14.25 6l1.036-.259a3.375 3.375 0 0 0 2.455-2.456L18 2.25l.259 1.035a3.375 3.375 0 0 0 2.456 2.456L21.75 6l-1.035.259a3.375 3.375 0 0 0-2.456 2.456z" />
            </svg>
            <span className="text-xs text-slate-500 truncate">
              This note was auto-generated by AI Scribe. Please review and edit as needed.
            </span>
          </div>

          {/* Actions */}
          <div className="flex items-center gap-2 flex-shrink-0">
            {/* Export as PDF */}
            <button className="flex items-center gap-1.5 text-xs border border-slate-200 text-slate-600 px-3.5 py-2 rounded-lg hover:bg-slate-50 transition">
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                <polyline points="14 2 14 8 20 8" />
                <line x1="9" y1="13" x2="15" y2="13" />
                <line x1="9" y1="17" x2="13" y2="17" />
              </svg>
              Export as PDF
            </button>

            {/* Finalize & Sign — gradient green like O section */}
            <button
              onClick={() => navigate("/continue-diagnosis")}
              className="flex items-center gap-1.5 text-xs text-white font-medium px-4 py-2 rounded-lg transition"
              style={{ background: "linear-gradient(135deg, #34d399, #059669)" }}
            >
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                <polyline points="22 4 12 14.01 9 11.01" />
              </svg>
              Finalize &amp; Sign
            </button>
          </div>
        </div>
      </footer>
      </PageContainer>
    </div>
  );
};

export default SoapDiagnosisPad;
