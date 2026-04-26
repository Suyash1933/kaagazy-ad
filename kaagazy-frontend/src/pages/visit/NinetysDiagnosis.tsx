import React, { useState, useEffect, useRef, useCallback } from "react";
import ReactDOM from "react-dom";
import { useNavigate, useSearchParams } from "react-router-dom";
import Sidebar from "../../components/Sidebar";
import PageContainer from "../../components/PageContainer";
import AllergiesPanel from "../../components/AllergiesPanel";
import { DEV_DOCTOR_ID, DEV_PATIENT_ID, IS_DEV, VITAL_RANGES } from "../../constants";
import { DiagnosisAPI, DiagnosisApiError, PatientInfo } from "../../services/diagnosis.service";
import { enqueue, setupAutoFlush } from "../../services/offline-sync.service";
import { useOfflineSync } from "../../hooks/useOfflineSync";
import DrugAPI, { DrugSearchResult } from "../../services/drug.service";

// ─── AIScribeModal ────────────────────────────────────────────────────────────
type ScribeStep = "idle" | "selected" | "transcribing" | "done";

const AIScribeModal: React.FC<{ onClose: () => void; onApply: () => void }> = ({ onClose, onApply }) => {
  const [step, setStep] = useState<ScribeStep>("idle");

  const handleChooseFile = () => {
    setStep("selected");
  };

  const handleTranscribe = () => {
    setStep("transcribing");
    setTimeout(() => setStep("done"), 2000);
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40"
      onClick={onClose}
    >
      <div
        className="bg-white rounded-3xl shadow-2xl w-[420px] mx-4 overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-start justify-between px-6 pt-6 pb-4">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-full flex items-center justify-center flex-shrink-0"
              style={{ background: "linear-gradient(135deg, #a855f7, #ec4899)" }}>
              <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                <line x1="12" y1="19" x2="12" y2="23" /><line x1="8" y1="23" x2="16" y2="23" />
              </svg>
            </div>
            <div>
              <p className="text-base font-bold text-slate-900">AI Scribe Assistant</p>
              <p className="text-sm text-slate-500">Upload consultation audio for auto-transcription</p>
            </div>
          </div>
          <button onClick={onClose} className="w-8 h-8 flex items-center justify-center rounded-full hover:bg-slate-100 text-slate-400 transition-colors flex-shrink-0">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
              <line x1="18" y1="6" x2="6" y2="18" /><line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>

        <div className="px-6 pb-6 flex flex-col gap-5">
          {/* Upload area */}
          <div className="rounded-2xl bg-slate-50 border border-slate-200 px-6 py-8 flex flex-col items-center gap-3">
            {step === "idle" && (
              <>
                <div className="w-16 h-16 rounded-full flex items-center justify-center"
                  style={{ background: "linear-gradient(135deg, #f3e8ff, #fce7f3)" }}>
                  <svg className="w-7 h-7" fill="none" stroke="#a855f7" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                    <polyline points="17 8 12 3 7 8" />
                    <line x1="12" y1="3" x2="12" y2="15" />
                  </svg>
                </div>
                <div className="text-center">
                  <p className="text-sm font-semibold text-slate-800">Upload Voice Note</p>
                  <p className="text-xs text-slate-400 mt-1">Drag and drop your audio file here, or click to browse</p>
                </div>
                <button onClick={handleChooseFile}
                  className="flex items-center gap-2 px-6 py-2.5 rounded-full text-white text-sm font-semibold transition-opacity hover:opacity-90"
                  style={{ background: "linear-gradient(135deg, #a855f7, #ec4899)" }}>
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                    <polyline points="17 8 12 3 7 8" />
                    <line x1="12" y1="3" x2="12" y2="15" />
                  </svg>
                  Choose Audio File
                </button>
                <p className="text-xs text-slate-400">Supported formats: MP3, WAV, M4A, OGG (Max 100MB)</p>
              </>
            )}

            {step === "selected" && (
              <>
                <div className="w-16 h-16 rounded-full bg-purple-100 flex items-center justify-center">
                  <svg className="w-7 h-7 text-purple-500" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                    <path d="M9 18V5l12-2v13" /><circle cx="6" cy="18" r="3" /><circle cx="18" cy="16" r="3" />
                  </svg>
                </div>
                <div className="text-center">
                  <p className="text-sm font-semibold text-slate-800">consultation_recording.mp3</p>
                  <p className="text-xs text-slate-400 mt-1">4.2 MB · Ready to transcribe</p>
                </div>
                <button onClick={handleTranscribe}
                  className="flex items-center gap-2 px-6 py-2.5 rounded-full text-white text-sm font-semibold transition-opacity hover:opacity-90"
                  style={{ background: "linear-gradient(135deg, #a855f7, #ec4899)" }}>
                  Transcribe Now
                </button>
                <button onClick={() => setStep("idle")} className="text-xs text-slate-400 hover:text-slate-600 transition-colors">
                  Choose a different file
                </button>
              </>
            )}

            {step === "transcribing" && (
              <>
                <div className="w-16 h-16 rounded-full bg-purple-100 flex items-center justify-center animate-pulse">
                  <svg className="w-7 h-7 text-purple-500" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                    <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
                    <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                    <line x1="12" y1="19" x2="12" y2="23" /><line x1="8" y1="23" x2="16" y2="23" />
                  </svg>
                </div>
                <p className="text-sm font-semibold text-slate-800">Transcribing audio…</p>
                <div className="w-full bg-slate-200 rounded-full h-1.5 overflow-hidden">
                  <div className="h-1.5 rounded-full animate-pulse" style={{ width: "65%", background: "linear-gradient(135deg, #a855f7, #ec4899)" }} />
                </div>
                <p className="text-xs text-slate-400">This usually takes a few seconds</p>
              </>
            )}

            {step === "done" && (
              <>
                <div className="w-16 h-16 rounded-full bg-emerald-100 flex items-center justify-center">
                  <svg className="w-7 h-7 text-emerald-500" fill="none" stroke="currentColor" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                    <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" /><polyline points="22 4 12 14.01 9 11.01" />
                  </svg>
                </div>
                <p className="text-sm font-semibold text-slate-800">Transcription Complete</p>
                <p className="text-xs text-slate-500 text-center leading-relaxed">
                  "Patient presents with persistent headache and mild fever for 3 days. No known allergies. Reports fatigue and occasional dizziness…"
                </p>
                <button onClick={onApply}
                  className="flex items-center gap-2 px-6 py-2.5 rounded-full text-white text-sm font-semibold transition-opacity hover:opacity-90"
                  style={{ background: "linear-gradient(135deg, #10b981, #059669)" }}>
                  Apply to SOAP Note
                </button>
              </>
            )}
          </div>

          {/* Tap to start mic */}
          {(step === "idle" || step === "selected") && (
            <div className="flex flex-col items-center gap-2">
              <button className="w-24 h-24 rounded-full flex items-center justify-center transition-opacity hover:opacity-90"
                style={{ background: "linear-gradient(135deg, #3b82f6, #a855f7)" }}>
                <svg className="w-10 h-10 text-white/60" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                  <line x1="1" y1="1" x2="23" y2="23" />
                  <path d="M9 9v3a3 3 0 0 0 5.12 2.12M15 9.34V4a3 3 0 0 0-5.94-.6" />
                  <path d="M17 16.95A7 7 0 0 1 5 12v-2m14 0v2a7 7 0 0 1-.11 1.23" />
                  <line x1="12" y1="19" x2="12" y2="23" /><line x1="8" y1="23" x2="16" y2="23" />
                </svg>
              </button>
              <p className="text-sm font-semibold text-slate-800">Tap to start AI Scribe</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

// ─── Header icons ─────────────────────────────────────────────────────────────
const IcStethoscope = () => (
  <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M4.8 2.3A.3.3 0 1 0 5 2H4a2 2 0 0 0-2 2v5a6 6 0 0 0 6 6 6 6 0 0 0 6-6V4a2 2 0 0 0-2-2h-1a.2.2 0 1 0 .3.3" />
    <path d="M8 15v1a6 6 0 0 0 6 6v0a6 6 0 0 0 6-6v-4" /><circle cx="20" cy="10" r="2" />
  </svg>
);
const IcSparkle = () => (
  <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 0 0-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 0 0 3.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 0 0 3.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 0 0-3.09 3.09z" />
    <path d="M18.259 8.715L18 9.75l-.259-1.035a3.375 3.375 0 0 0-2.455-2.456L14.25 6l1.036-.259a3.375 3.375 0 0 0 2.455-2.456L18 2.25l.259 1.035a3.375 3.375 0 0 0 2.456 2.456L21.75 6l-1.035.259a3.375 3.375 0 0 0-2.456 2.456z" />
  </svg>
);
const IcSave = () => (
  <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z" />
    <polyline points="17 21 17 13 7 13 7 21" /><polyline points="7 3 7 8 15 8" />
  </svg>
);
const IcSend = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M22 2 11 13" /><path d="M22 2 15 22 11 13 2 9l20-7z" />
  </svg>
);
const IcCheckCircle = () => (
  <svg className="w-3.5 h-3.5 text-emerald-500 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" /><polyline points="22 4 12 14.01 9 11.01" />
  </svg>
);
const IcInfoCircle = () => (
  <svg className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <circle cx="12" cy="12" r="10" />
    <line x1="12" y1="8" x2="12" y2="12" /><line x1="12" y1="16" x2="12.01" y2="16" />
  </svg>
);

// ─── Vital icons (cyan, w-5 h-5) ─────────────────────────────────────────────
const VIcHeart = () => (
  <svg className="w-5 h-5 text-cyan-600" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" />
  </svg>
);
const VIcThermometer = () => (
  <svg className="w-5 h-5 text-cyan-600" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M14 14.76V3.5a2.5 2.5 0 0 0-5 0v11.26a4.5 4.5 0 1 0 5 0z" />
  </svg>
);
const VIcPulse = () => (
  <svg className="w-5 h-5 text-cyan-600" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
  </svg>
);
const VIcDroplet = () => (
  <svg className="w-5 h-5 text-cyan-600" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z" />
  </svg>
);
const VIcWind = () => (
  <svg className="w-5 h-5 text-cyan-600" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M9.59 4.59A2 2 0 1 1 11 8H2m10.59 11.41A2 2 0 1 0 14 16H2m15.73-8.27A2.5 2.5 0 1 1 19.5 12H2" />
  </svg>
);
const VIcScale = () => (
  <svg className="w-5 h-5 text-cyan-600" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z" />
    <path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z" />
    <path d="M7 21h10" /><line x1="12" y1="3" x2="12" y2="21" />
    <path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2" />
  </svg>
);
const VIcBloodDrop = () => (
  <svg className="w-5 h-5 text-cyan-600" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z" />
    <path d="M12 12v4" /><path d="M10 14h4" />
  </svg>
);

// ─── Types & data ─────────────────────────────────────────────────────────────
interface VitalEntry {
  label: string;
  value: string;
  unit: string;
  icon: React.ReactNode;
  status: "normal" | "high" | "low";
  placeholder?: string;
  readonly?: boolean;
}

const VITALS: VitalEntry[] = [
  { label: "Heart Rate",    value: "", unit: "bpm",   icon: <VIcHeart />,       status: "normal", placeholder: "72"     },
  { label: "Temperature",   value: "", unit: "°C",    icon: <VIcThermometer />, status: "normal", placeholder: "37.0"   },
  { label: "Blood Pressure",value: "", unit: "mmHg",  icon: <VIcPulse />,       status: "normal", placeholder: "120/80" },
  { label: "SpO2",          value: "", unit: "%",     icon: <VIcDroplet />,     status: "normal", placeholder: "98"     },
  { label: "Respiration",   value: "", unit: "/min",  icon: <VIcWind />,        status: "normal", placeholder: "16"     },
  { label: "Height",        value: "", unit: "cm",    icon: <VIcScale />,       status: "normal", placeholder: "170"    },
  { label: "Weight",        value: "", unit: "kg",    icon: <VIcScale />,       status: "normal", placeholder: "70"     },
  { label: "BMI",           value: "", unit: "kg/m²", icon: <VIcScale />,       status: "normal", placeholder: "—",     readonly: true },
  { label: "Blood Sugar",   value: "", unit: "mg/dL", icon: <VIcBloodDrop />,   status: "normal", placeholder: "90"     },
];

type VitalValidator = {
  /** Strip characters that are never valid for this field */
  filter: (v: string) => string;
  /** Derive status badge from the current value */
  getStatus: (v: string) => VitalEntry["status"];
};

const VITAL_VALIDATORS: VitalValidator[] = [
  // Heart Rate — integers only
  {
    filter: v => v.replace(/[^\d]/g, ""),
    getStatus: v => {
      const n = parseInt(v);
      if (!v || isNaN(n)) return "normal";
      if (n > 100) return "high";
      if (n < 60)  return "low";
      return "normal";
    },
  },
  // Temperature — decimal °C
  {
    filter: v => v.replace(/[^\d.]/g, "").replace(/(\..*)\./g, "$1"),
    getStatus: v => {
      const n = parseFloat(v);
      if (!v || isNaN(n)) return "normal";
      if (n > 37.5) return "high";
      if (n < 36)   return "low";
      return "normal";
    },
  },
  // Blood Pressure — digits and "/" only, status from sys/dia pair
  {
    filter: v => v.replace(/[^\d/]/g, ""),
    getStatus: v => {
      if (!/^\d+\/\d+$/.test(v)) return "normal";
      const [sys, dia] = v.split("/").map(Number);
      if (sys > 140 || dia > 90) return "high";
      if (sys < 90  || dia < 60) return "low";
      return "normal";
    },
  },
  // SpO2 — integers only
  {
    filter: v => v.replace(/[^\d]/g, ""),
    getStatus: v => {
      const n = parseInt(v);
      if (!v || isNaN(n)) return "normal";
      if (n < 94) return "low";
      return "normal";
    },
  },
  // Respiration — integers only
  {
    filter: v => v.replace(/[^\d]/g, ""),
    getStatus: v => {
      const n = parseInt(v);
      if (!v || isNaN(n)) return "normal";
      if (n > 20) return "high";
      if (n < 12) return "low";
      return "normal";
    },
  },
  // Height — decimal cm
  {
    filter: v => v.replace(/[^\d.]/g, "").replace(/(\..*)\./g, "$1"),
    getStatus: () => "normal" as const,
  },
  // Weight — decimal kg
  {
    filter: v => v.replace(/[^\d.]/g, "").replace(/(\..*)\./g, "$1"),
    getStatus: () => "normal" as const,
  },
  // BMI — readonly, auto-calculated (no user input)
  {
    filter: v => v,
    getStatus: v => {
      const n = parseFloat(v);
      if (!v || isNaN(n)) return "normal";
      if (n > 30)   return "high";
      if (n < 18.5) return "low";
      return "normal";
    },
  },
  // Blood Sugar — integers only
  {
    filter: v => v.replace(/[^\d]/g, ""),
    getStatus: v => {
      const n = parseInt(v);
      if (!v || isNaN(n)) return "normal";
      if (n > 140) return "high";
      if (n < 70)  return "low";
      return "normal";
    },
  },
];

const STATUS_STYLE: Record<VitalEntry["status"], string> = {
  normal: "text-emerald-600 bg-emerald-50 border-emerald-200",
  high:   "text-red-600 bg-red-50 border-red-200",
  low:    "text-amber-600 bg-amber-50 border-amber-200",
};

// ─── Vitals Overview panel ────────────────────────────────────────────────────
interface VitalsOverviewProps {
  vitals: VitalEntry[];
  onUpdate: (index: number, value: string) => void;
}
const VitalsOverview: React.FC<VitalsOverviewProps> = ({ vitals, onUpdate }) => {
  const hasAnyValue = vitals.some(v => v.value.trim() !== "");
  const allNormal   = vitals.every(v => v.status === "normal");

  const [tooltip, setTooltip] = useState<{ label: string; rect: DOMRect } | null>(null);

  const showTooltip = (label: string, e: React.MouseEvent<HTMLSpanElement>) => {
    if (!VITAL_RANGES[label]) return;
    setTooltip({ label, rect: e.currentTarget.getBoundingClientRect() });
  };
  const hideTooltip = () => setTooltip(null);

  const TOOLTIP_W = 176; // w-44 = 11rem = 176px

  return (
    <div className="bg-white rounded-2xl border border-slate-100 shadow-sm px-4 pt-4 pb-2">
      {/* Header */}
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-[15px] font-bold text-slate-900">Vitals Overview</h2>
        {hasAnyValue && allNormal && (
          <span className="text-xs font-medium text-emerald-600 border border-emerald-300 bg-emerald-50 rounded-full px-3 py-1">
            All Normal
          </span>
        )}
      </div>

      {/* Vital rows */}
      {vitals.map((v, i) => (
        <div
          key={v.label}
          className={`flex items-center gap-3 py-3 ${i < vitals.length - 1 ? "border-b border-slate-100" : ""}`}
        >
          {/* Icon box */}
          <div className="w-10 h-10 rounded-xl bg-cyan-100 flex items-center justify-center flex-shrink-0">
            {v.icon}
          </div>

          {/* Label + editable value */}
          <div className="flex-1 min-w-0">
            <p className="text-xs font-medium text-slate-500 leading-tight">{v.label}</p>
            {v.readonly ? (
              <div className="flex items-baseline gap-1 mt-0.5">
                <span className="text-lg font-bold text-slate-400 leading-tight min-w-[2rem]">
                  {v.value || "—"}
                </span>
                <span className="text-xs font-medium text-cyan-500">{v.unit}</span>
              </div>
            ) : v.label === "Blood Pressure" ? (() => {
              const parts = v.value.split("/");
              const sys = parts[0] ?? "";
              const dia = parts.length > 1 ? parts[1] : "";
              return (
                <div className="flex items-baseline gap-0.5 mt-0.5">
                  <input
                    type="text"
                    value={sys}
                    placeholder="120"
                    onChange={e => onUpdate(i, e.target.value.replace(/[^\d]/g, "") + "/" + dia)}
                    className="w-10 text-lg font-bold text-slate-800 leading-tight bg-transparent border-b-2 border-transparent hover:border-slate-200 focus:border-cyan-400 focus:outline-none transition-colors text-center"
                  />
                  <span className="text-base font-bold text-slate-400 select-none">/</span>
                  <input
                    type="text"
                    value={dia}
                    placeholder="80"
                    onChange={e => onUpdate(i, sys + "/" + e.target.value.replace(/[^\d]/g, ""))}
                    className="w-10 text-lg font-bold text-slate-800 leading-tight bg-transparent border-b-2 border-transparent hover:border-slate-200 focus:border-cyan-400 focus:outline-none transition-colors text-center"
                  />
                  <span className="text-xs font-medium text-cyan-500 ml-1">{v.unit}</span>
                </div>
              );
            })() : (
              <div className="flex items-baseline gap-1 mt-0.5">
                <input
                  type="text"
                  value={v.value}
                  placeholder={v.placeholder}
                  onChange={e => onUpdate(i, e.target.value)}
                  className="w-20 text-lg font-bold text-slate-800 leading-tight bg-transparent border-b-2 border-transparent hover:border-slate-200 focus:border-cyan-400 focus:outline-none transition-colors"
                />
                <span className="text-xs font-medium text-cyan-500">{v.unit}</span>
              </div>
            )}
          </div>

          {/* Status badge — hover triggers portal tooltip */}
          <div className="flex-shrink-0">
            <span
              className={`text-xs font-medium border rounded-full px-2.5 py-0.5 cursor-default ${STATUS_STYLE[v.status]}`}
              onMouseEnter={e => showTooltip(v.label, e)}
              onMouseLeave={hideTooltip}
            >
              {v.status}
            </span>
          </div>
        </div>
      ))}

      {/* Portal tooltip — renders at document.body, escapes all overflow containers */}
      {tooltip && VITAL_RANGES[tooltip.label] && ReactDOM.createPortal(
        <div
          className="pointer-events-none"
          style={{
            position: "fixed",
            top:  tooltip.rect.top - 8,
            left: Math.min(
              tooltip.rect.right - TOOLTIP_W,
              window.innerWidth - TOOLTIP_W - 8,
            ),
            transform: "translateY(-100%)",
            zIndex: 9999,
          }}
        >
          <div className="bg-slate-900 text-white text-[11px] rounded-xl px-3 py-2.5 shadow-2xl border border-slate-700/60" style={{ width: TOOLTIP_W }}>
            <p className="font-semibold text-slate-100 mb-2">
              {tooltip.label} <span className="font-normal text-slate-400">({VITAL_RANGES[tooltip.label].unit})</span>
            </p>
            <div className="flex flex-col gap-1">
              {VITAL_RANGES[tooltip.label].rows.map(r => (
                <div key={r.label} className="flex items-center justify-between gap-3">
                  <span className={`font-medium ${r.color} w-12`}>{r.label}</span>
                  <span className="text-slate-300 tabular-nums">{r.value}</span>
                </div>
              ))}
            </div>
            {/* Arrow */}
            <div className="absolute top-full right-3 w-0 h-0 border-l-4 border-r-4 border-t-4 border-l-transparent border-r-transparent border-t-slate-900" />
          </div>
        </div>,
        document.body,
      )}
    </div>
  );
};

// ─── Chief Complaint panel ────────────────────────────────────────────────────
const IcSearch = () => (
  <svg className="w-4 h-4 text-slate-500 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <circle cx="11" cy="11" r="8" /><path d="m21 21-4.35-4.35" />
  </svg>
);
const IcMic = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
    <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
    <line x1="12" y1="19" x2="12" y2="23" /><line x1="8" y1="23" x2="16" y2="23" />
  </svg>
);

interface ChiefComplaintPanelProps {
  value: string;
  onChange: (v: string) => void;
  onScribeClick: () => void;
}
const ChiefComplaintPanel: React.FC<ChiefComplaintPanelProps> = ({ value, onChange, onScribeClick }) => (
  <div className="w-full bg-white rounded-2xl border border-slate-100 shadow-sm p-4 flex flex-col gap-3">
    {/* Title */}
    <div className="flex items-center gap-2">
      <IcSearch />
      <h2 className="text-[15px] font-bold text-slate-800">Chief Complaint &amp; Symptoms</h2>
    </div>

    {/* Input area */}
    <div className="bg-slate-100 rounded-xl p-3 flex flex-col gap-2">
      <textarea
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Describe symptoms..."
        rows={4}
        className="w-full bg-transparent text-sm text-slate-700 outline-none placeholder:text-slate-400 resize-none leading-relaxed"
      />
      <div className="flex justify-end">
        <button onClick={onScribeClick} className="flex items-center gap-1.5 px-4 py-2 rounded-full bg-purple-600 hover:bg-purple-700 text-white text-sm font-semibold transition-colors">
          <span className="text-white"><IcMic /></span>
          AI Scribe
        </button>
      </div>
    </div>
  </div>
);

// ─── AI Diagnostic Suggestions panel ─────────────────────────────────────────
const IcBrain = () => (
  <svg className="w-5 h-5 text-violet-600 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96-.46 2.5 2.5 0 0 1-1.07-4.748A3.5 3.5 0 0 1 7 5.5a2.5 2.5 0 0 1 2.5-3.5z" />
    <path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96-.46 2.5 2.5 0 0 0 1.07-4.748A3.5 3.5 0 0 0 17 5.5a2.5 2.5 0 0 0-2.5-3.5z" />
  </svg>
);

interface DiagnosisEntry {
  name: string;
  icd: string;
  rationale: string;
  confidence: number;
  confidenceColor: string;
}

const AI_DIAGNOSES: DiagnosisEntry[] = [
  { name: "Viral Upper Respiratory Infection", icd: "J06.9",   rationale: "Fever + headache + fatigue pattern",      confidence: 87, confidenceColor: "#22c55e" },
  { name: "Tension-Type Headache",             icd: "G44.209", rationale: "Persistent headache primary symptom",     confidence: 72, confidenceColor: "#f59e0b" },
  { name: "Influenza (Flu)",                   icd: "J11.1",   rationale: "Seasonal pattern + systemic symptoms",   confidence: 65, confidenceColor: "#f59e0b" },
];

interface AIDiagnosticPanelProps {
  suggestions: DiagnosisEntry[];
  onAdd: (dx: DiagnosisEntry) => void;
}

const AIDiagnosticPanel: React.FC<AIDiagnosticPanelProps> = ({ suggestions, onAdd }) => {
  if (suggestions.length === 0) return null;

  return (
    <div className="w-full bg-white rounded-2xl border border-slate-100 shadow-sm p-4 flex flex-col gap-3">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <IcBrain />
          <h2 className="text-[15px] font-bold text-slate-800">AI Diagnostic Suggestions</h2>
        </div>
        <span className="flex items-center gap-1.5 px-3 py-1 rounded-full border border-purple-200 bg-purple-50 text-purple-600 text-xs font-medium">
          <IcSparkle />
          Powered by ML
        </span>
      </div>

      {/* Diagnosis cards */}
      <div className="flex flex-col gap-3">
        {suggestions.map((dx) => (
          <div key={dx.icd} className="border border-slate-200 rounded-xl p-3 flex flex-col gap-2.5">
            {/* Name + confidence */}
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="text-sm font-bold text-slate-800 leading-snug">{dx.name}</p>
                <p className="text-xs text-slate-500 mt-0.5">ICD:<br />{dx.icd}</p>
              </div>
              <div className="text-right flex-shrink-0 flex flex-col items-end gap-2.5">
                <div className="flex flex-col items-end">
                  <p className="text-2xl font-bold leading-none" style={{ color: dx.confidenceColor }}>{dx.confidence}%</p>
                  <p className="text-xs text-slate-400 mt-0.5">confidence</p>
                </div>
                <button
                  onClick={() => onAdd(dx)}
                  className="px-3 py-1.5 rounded-lg bg-blue-50 text-blue-600 hover:bg-blue-100 transition-colors text-xs font-semibold flex items-center gap-1"
                >
                  <IcPlus /> Add
                </button>
              </div>
            </div>

            {/* Rationale pill */}
            <div className="bg-slate-100 rounded-lg px-3 py-2 text-xs text-slate-600">
              {dx.rationale}
            </div>

            {/* Progress bar */}
            <div className="h-1.5 bg-slate-200 rounded-full overflow-hidden">
              <div className="h-full bg-slate-900 rounded-full" style={{ width: `${dx.confidence}%` }} />
            </div>
          </div>
        ))}
      </div>

      {/* Add custom */}
      <button className="w-full flex items-center justify-center gap-2 py-3 border border-slate-200 rounded-xl text-sm font-medium text-slate-700 hover:bg-slate-50 transition-colors">
        <span className="text-base leading-none">+</span>
        Add Custom Diagnosis
      </button>
    </div>
  );
};

interface SelectedDiagnosesPanelProps {
  diagnoses: DiagnosisEntry[];
  onRemove: (dx: DiagnosisEntry) => void;
}

const SelectedDiagnosesPanel: React.FC<SelectedDiagnosesPanelProps> = ({ diagnoses, onRemove }) => {
  if (diagnoses.length === 0) return null;

  return (
    <div className="w-full bg-white rounded-2xl border border-slate-100 shadow-sm p-4 flex flex-col gap-3">
      <div className="flex items-center gap-2">
        <div className="w-5 h-5 rounded-md bg-blue-100 flex items-center justify-center">
          <svg className="w-3.5 h-3.5 text-blue-600" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
            <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" /><polyline points="22 4 12 14.01 9 11.01" />
          </svg>
        </div>
        <h2 className="text-[15px] font-bold text-slate-800">Selected Diagnoses</h2>
      </div>
      <div className="flex flex-col gap-3">
        {diagnoses.map((dx) => (
          <div key={dx.icd} className="border border-blue-200 bg-blue-50/50 rounded-xl p-3 flex flex-col gap-2.5">
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="text-sm font-bold text-slate-800 leading-snug">{dx.name}</p>
                <p className="text-xs text-slate-500 mt-0.5">ICD:<br />{dx.icd}</p>
              </div>
              <div className="text-right flex-shrink-0">
                <button
                  onClick={() => onRemove(dx)}
                  className="px-3 py-1.5 rounded-lg bg-red-50 text-red-600 hover:bg-red-100 transition-colors text-xs font-semibold flex items-center gap-1"
                >
                  <IcX /> Remove
                </button>
              </div>
            </div>
            <div className="bg-white rounded-lg px-3 py-2 text-xs text-slate-600 border border-slate-100">
              {dx.rationale}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

// ─── Clinical Notes panel ─────────────────────────────────────────────────────
const IcFileText = () => (
  <svg className="w-4 h-4 text-slate-700 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z" />
    <polyline points="14 2 14 8 20 8" />
    <line x1="16" y1="13" x2="8" y2="13" /><line x1="16" y1="17" x2="8" y2="17" /><line x1="10" y1="9" x2="8" y2="9" />
  </svg>
);
const IcMicTeal = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
    <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
    <line x1="12" y1="19" x2="12" y2="23" /><line x1="8" y1="23" x2="16" y2="23" />
  </svg>
);

interface ClinicalNotesPanelProps {
  value: string;
  onChange: (v: string) => void;
}
const ClinicalNotesPanel: React.FC<ClinicalNotesPanelProps> = ({ value, onChange }) => (
  <div className="w-full bg-white rounded-2xl border border-slate-100 shadow-sm p-4 flex flex-col gap-3">
    {/* Header */}
    <div className="flex items-center justify-between">
      <div className="flex items-center gap-2">
        <IcFileText />
        <h2 className="text-[15px] font-bold text-slate-800">Clinical Notes</h2>
      </div>
      <button className="flex items-center gap-1.5 text-cyan-600 text-sm font-medium hover:text-cyan-700 transition-colors">
        <IcMicTeal />
        Voice Input
      </button>
    </div>

    {/* Textarea */}
    <div className="bg-slate-100 rounded-xl px-3 py-3">
      <textarea
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Additional observations, treatment plan, patient education..."
        rows={4}
        className="w-full bg-transparent text-sm text-slate-700 outline-none placeholder:text-slate-400 resize-none leading-relaxed"
      />
    </div>
  </div>
);

// ─── Right-panel icons ────────────────────────────────────────────────────────
const IcZap = () => (
  <svg className="w-4 h-4 text-slate-700 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" />
  </svg>
);
const IcCalendar = () => (
  <svg className="w-4 h-4 text-slate-700 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <rect x="3" y="4" width="18" height="18" rx="2" /><path d="M16 2v4M8 2v4M3 10h18" />
  </svg>
);
const IcTestTube = () => (
  <svg className="w-4 h-4 text-slate-700 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M14.5 2 20 7.5l-9.88 9.88a2.43 2.43 0 0 1-3.44-3.44z" />
    <path d="M10 6 4 12" /><path d="m7.01 17.87-1.17 1.17a2.43 2.43 0 0 1-3.43-3.43l1.17-1.17" />
  </svg>
);
const IcPill = () => (
  <svg className="w-4 h-4 text-slate-700 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="m10.5 20.5 10-10a4.95 4.95 0 1 0-7-7l-10 10a4.95 4.95 0 1 0 7 7Z" />
    <path d="m8.5 8.5 7 7" />
  </svg>
);
const IcX = () => (
  <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={2.5} strokeLinecap="round" viewBox="0 0 24 24">
    <path d="M18 6 6 18M6 6l12 12" />
  </svg>
);
const IcPlus = () => (
  <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={2.5} strokeLinecap="round" viewBox="0 0 24 24">
    <path d="M12 5v14M5 12h14" />
  </svg>
);

// ─── Medicine Kits panel ──────────────────────────────────────────────────────
const KITS = ["Fever Kit", "Cold & Flu", "Diabetes Set", "Pain Relief"];
const MedicineKitsPanel: React.FC = () => (
  <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-4 flex flex-col gap-3">
    <div className="flex items-center justify-between">
      <div className="flex items-center gap-2">
        <IcPill />
        <h2 className="text-[15px] font-bold text-slate-800">Medicine Kits</h2>
      </div>
      <span className="text-[10px] font-semibold text-amber-600 bg-amber-50 border border-amber-200 rounded-full px-2 py-0.5">
        Coming Soon
      </span>
    </div>
    <div className="grid grid-cols-2 gap-2">
      {KITS.map((kit) => (
        <button
          key={kit}
          disabled
          className="border border-slate-100 rounded-xl py-3 px-3 text-sm font-medium text-slate-400 bg-slate-50 cursor-not-allowed text-left"
        >
          {kit}
        </button>
      ))}
    </div>
  </div>
);

// ─── Medicines panel ──────────────────────────────────────────────────────────
interface MedicationItem {
  id: number;
  drug_id?: string;
  name: string;
  dosage: string;
  frequency: string;
  route: string;
  duration: string;
  quantity: string;
  instructions: string;
}

// ─── Add Medicine Modal ───────────────────────────────────────────────────────
interface AddMedicineModalProps {
  onClose: () => void;
  onAdd: (med: Omit<MedicationItem, "id">) => void;
}

const EMPTY_MED = { name: "", dosage: "", frequency: "", route: "", duration: "", quantity: "", instructions: "" };
const DOSAGE_UNITS = ["mg", "mcg", "g", "ml", "IU", "%"];

// Defense-in-depth: validate drug_id is a UUID before sending it back to the
// server. Backend already enforces this, but a corrupted search response or a
// future bug in the picker should not be able to put garbage on the wire.
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const isUuid = (v: unknown): v is string => typeof v === "string" && UUID_RE.test(v);

const FREQUENCY_MAX_LEN = 50;

function parseStrength(strength: string | null | undefined): { value: string; unit: string } | null {
  if (!strength || strength === "N/A") return null;
  const m = strength.match(/^(\d+\.?\d*)\s*([a-zA-Z%]+)/);
  if (!m) return null;
  return { value: m[1], unit: m[2] };
}

const AddMedicineModal: React.FC<AddMedicineModalProps> = ({ onClose, onAdd }) => {
  const [form, setForm]             = React.useState({ ...EMPTY_MED });
  const [dosageUnit, setDosageUnit] = React.useState("mg");
  const [selectedDrugId, setSelectedDrugId] = React.useState<string | undefined>(undefined);
  const [suggestions, setSuggestions] = React.useState<DrugSearchResult[]>([]);
  const [showSuggestions, setShowSuggestions] = React.useState(false);
  const [errors, setErrors] = React.useState<{ name?: string; dosage?: string; frequency?: string }>({});
  const searchTimeout = React.useRef<ReturnType<typeof setTimeout> | null>(null);
  const searchAbortRef = React.useRef<AbortController | null>(null);
  const nameWrapRef = React.useRef<HTMLDivElement>(null);

  // Close suggestions when clicking outside
  React.useEffect(() => {
    const handleClick = (e: MouseEvent) => {
      if (nameWrapRef.current && !nameWrapRef.current.contains(e.target as Node)) {
        setShowSuggestions(false);
      }
    };
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, []);

  // Cancel any in-flight drug search when the modal unmounts. Without this,
  // closing the modal mid-debounce / mid-fetch causes setState-on-unmounted
  // warnings and a wasted network round-trip.
  React.useEffect(() => {
    return () => {
      if (searchTimeout.current)  clearTimeout(searchTimeout.current);
      if (searchAbortRef.current) searchAbortRef.current.abort();
    };
  }, []);

  const handleNameChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    setForm(prev => ({ ...prev, name: val }));
    setSelectedDrugId(undefined);

    if (searchTimeout.current) clearTimeout(searchTimeout.current);
    if (searchAbortRef.current) searchAbortRef.current.abort();
    if (val.trim().length < 3) { setSuggestions([]); setShowSuggestions(false); return; }

    const controller = new AbortController();
    searchAbortRef.current = controller;

    searchTimeout.current = setTimeout(async () => {
      try {
        const results = await DrugAPI.searchDrugs(val.trim(), { signal: controller.signal });
        setSuggestions(results);
        setShowSuggestions(results.length > 0);
      } catch (err: unknown) {
        if (err instanceof Error && err.name === "AbortError") return;
        setSuggestions([]);
        setShowSuggestions(false);
      }
    }, 350);
  };

  const handleSelectSuggestion = (drug: DrugSearchResult) => {
    const brandPart = drug.drug_name !== drug.generic_name ? ` (${drug.drug_name})` : "";
    setForm(prev => ({ ...prev, name: `${drug.generic_name}${brandPart}` }));
    setSelectedDrugId(drug.drug_id);
    setSuggestions([]);
    setShowSuggestions(false);

    // Auto-populate dosage value + unit from strength/unit fields
    const parsed = parseStrength(drug.strength);
    if (parsed) {
      setForm(prev => ({ ...prev, dosage: parsed.value }));
      // drug.unit (explicit unit column) takes priority; fall back to unit parsed from strength string
      const unit = (drug.unit && DOSAGE_UNITS.includes(drug.unit))
        ? drug.unit
        : (DOSAGE_UNITS.includes(parsed.unit) ? parsed.unit : dosageUnit);
      setDosageUnit(unit);
    } else if (drug.unit && DOSAGE_UNITS.includes(drug.unit)) {
      setDosageUnit(drug.unit);
    }
  };

  const set = (field: keyof typeof EMPTY_MED) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) =>
    setForm((prev) => ({ ...prev, [field]: e.target.value }));

  const handleSubmit = () => {
    const errs: typeof errors = {};
    if (!form.name.trim())      errs.name      = "Required";
    if (!form.dosage.trim())    errs.dosage    = "Required";
    if (!form.frequency.trim()) errs.frequency = "Required";
    if (Object.keys(errs).length) { setErrors(errs); return; }
    onAdd({
      ...form,
      drug_id:   isUuid(selectedDrugId) ? selectedDrugId : undefined,
      dosage:    form.dosage.trim() + dosageUnit,
      frequency: form.frequency.trim(),
    });
    onClose();
  };

  const labelCls = "text-xs font-medium text-slate-600";
  const inputCls = "w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-sm text-slate-800 outline-none focus:border-blue-400 transition-colors placeholder:text-slate-400";
  const errCls   = "text-xs text-red-500 mt-0.5";

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40" onClick={onClose}>
      <div
        className="bg-white rounded-3xl shadow-2xl w-[480px] mx-4 overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-6 pt-6 pb-4 border-b border-slate-100">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-2xl bg-blue-50 flex items-center justify-center flex-shrink-0">
              <IcPill />
            </div>
            <p className="text-base font-bold text-slate-900">Add Medicine</p>
          </div>
          <button onClick={onClose} className="w-8 h-8 flex items-center justify-center rounded-full hover:bg-slate-100 text-slate-400 transition-colors">
            <IcX />
          </button>
        </div>

        {/* Form */}
        <div className="px-6 py-5 flex flex-col gap-4 max-h-[70vh] overflow-y-auto">

          {/* Name — autocomplete, required */}
          <div className="flex flex-col gap-1" ref={nameWrapRef}>
            <label className={labelCls}>Medicine Name <span className="text-red-500">*</span></label>
            <div className="relative">
              <input
                value={form.name}
                onChange={handleNameChange}
                onFocus={() => suggestions.length > 0 && setShowSuggestions(true)}
                placeholder="Search brand or generic name…"
                autoComplete="off"
                className={inputCls}
              />
              {showSuggestions && (
                <ul className="absolute z-10 top-full mt-1 w-full bg-white border border-slate-200 rounded-xl shadow-lg max-h-48 overflow-y-auto">
                  {suggestions.map(drug => (
                    <li
                      key={drug.drug_id}
                      onMouseDown={() => handleSelectSuggestion(drug)}
                      className="px-3 py-2.5 cursor-pointer hover:bg-blue-50 flex items-center justify-between gap-2"
                    >
                      <span className="text-sm text-slate-800 font-medium truncate">
                        {drug.generic_name}
                        {drug.drug_name !== drug.generic_name && (
                          <span className="text-slate-400 font-normal"> · {drug.drug_name}</span>
                        )}
                      </span>
                      <span className="text-xs text-slate-500 whitespace-nowrap flex-shrink-0">
                        {drug.strength}
                        {drug.is_controlled_substance && (
                          <span className="ml-1.5 text-red-500 font-semibold">CD</span>
                        )}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            {errors.name && <p className={errCls}>{errors.name}</p>}
          </div>

          {/* Dosage + Frequency — required */}
          <div className="grid grid-cols-2 gap-3">
            <div className="flex flex-col gap-1">
              <label className={labelCls}>Dosage <span className="text-red-500">*</span></label>
              <div className="flex gap-1.5">
                <input
                  value={form.dosage}
                  onChange={e => setForm(prev => ({ ...prev, dosage: e.target.value.replace(/[^\d.]/g, "") }))}
                  placeholder="e.g. 500"
                  className="flex-1 min-w-0 bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-sm text-slate-800 outline-none focus:border-blue-400 transition-colors placeholder:text-slate-400"
                />
                <select
                  value={dosageUnit}
                  onChange={e => setDosageUnit(e.target.value)}
                  className="bg-slate-50 border border-slate-200 rounded-xl px-2 py-2 text-sm text-slate-800 outline-none focus:border-blue-400 transition-colors"
                >
                  {DOSAGE_UNITS.map(u => <option key={u}>{u}</option>)}
                </select>
              </div>
              {errors.dosage && <p className={errCls}>{errors.dosage}</p>}
            </div>
            <div className="flex flex-col gap-1">
              <label className={labelCls}>Frequency <span className="text-red-500">*</span></label>
              <input
                value={form.frequency}
                onChange={set("frequency")}
                placeholder="e.g. Twice daily, 1-0-1"
                maxLength={FREQUENCY_MAX_LEN}
                className={inputCls}
              />
              {errors.frequency && <p className={errCls}>{errors.frequency}</p>}
            </div>
          </div>

          {/* Route + Duration */}
          <div className="grid grid-cols-2 gap-3">
            <div className="flex flex-col gap-1">
              <label className={labelCls}>Route</label>
              <select value={form.route} onChange={set("route")} className={inputCls}>
                <option value="">Select…</option>
                <option>Oral</option>
                <option>Topical</option>
                <option>Intravenous</option>
                <option>Intramuscular</option>
                <option>Subcutaneous</option>
                <option>Inhalation</option>
                <option>Sublingual</option>
                <option>Rectal</option>
                <option>Ophthalmic</option>
                <option>Otic</option>
                <option>Nasal</option>
              </select>
            </div>
            <div className="flex flex-col gap-1">
              <label className={labelCls}>Duration</label>
              <input value={form.duration} onChange={set("duration")} placeholder="e.g. 7 days" className={inputCls} />
            </div>
          </div>

          {/* Quantity */}
          <div className="flex flex-col gap-1">
            <label className={labelCls}>Quantity</label>
            <input
              type="number"
              min={1}
              value={form.quantity}
              onChange={set("quantity")}
              placeholder="Number of units to dispense"
              className={inputCls}
            />
          </div>

          {/* Instructions */}
          <div className="flex flex-col gap-1">
            <label className={labelCls}>Patient Instructions</label>
            <textarea
              value={form.instructions}
              onChange={set("instructions")}
              placeholder="e.g. Take after meals with water"
              rows={3}
              className={`${inputCls} resize-none leading-relaxed`}
            />
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-2 px-6 py-4 border-t border-slate-100">
          <button onClick={onClose} className="px-4 py-2 rounded-xl border border-slate-200 text-sm font-medium text-slate-600 hover:bg-slate-50 transition-colors">
            Cancel
          </button>
          <button
            onClick={handleSubmit}
            className="flex items-center gap-2 px-5 py-2 rounded-xl text-white text-sm font-semibold hover:opacity-90 transition-opacity bg-gradient-to-br from-blue-500 to-sky-400 shadow-sm"
          >
            <IcPlus />
            Add Medicine
          </button>
        </div>
      </div>
    </div>
  );
};

// ─── Lab Tests panel ──────────────────────────────────────────────────────────
interface LabTestsPanelProps {
  value: string;
  onChange: (v: string) => void;
}
const LabTestsPanel: React.FC<LabTestsPanelProps> = ({ value, onChange }) => (
  <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-4 flex flex-col gap-3">
    <div className="flex items-center gap-2">
      <IcTestTube />
      <h2 className="text-[15px] font-bold text-slate-800">Lab Tests</h2>
    </div>
    <input
      value={value}
      onChange={(e) => onChange(e.target.value)}
      placeholder="CBC, Blood Sugar..."
      className="w-full bg-slate-100 rounded-xl px-3 py-2.5 text-sm text-slate-700 outline-none placeholder:text-slate-400"
    />
  </div>
);

// ─── Advice panel ─────────────────────────────────────────────────────────────
interface AdvicePanelProps {
  value: string;
  onChange: (v: string) => void;
}
const AdvicePanel: React.FC<AdvicePanelProps> = ({ value, onChange }) => (
  <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-4 flex flex-col gap-3">
    <div className="flex items-center gap-2">
      <IcZap />
      <h2 className="text-[15px] font-bold text-slate-800">Advice</h2>
    </div>
    <div className="bg-slate-100 rounded-xl px-3 py-3">
      <textarea
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Rest, hydration..."
        rows={3}
        className="w-full bg-transparent text-sm text-slate-700 outline-none placeholder:text-slate-400 resize-none leading-relaxed"
      />
    </div>
  </div>
);

// ─── Follow-Up panel ──────────────────────────────────────────────────────────
interface FollowUpPanelProps {
  value: string;
  onChange: (v: string) => void;
}
const FollowUpPanel: React.FC<FollowUpPanelProps> = ({ value, onChange }) => (
  <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-4 flex flex-col gap-3">
    <div className="flex items-center gap-2">
      <IcCalendar />
      <h2 className="text-[15px] font-bold text-slate-800">Follow-Up</h2>
    </div>
    <input
      type="date"
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="w-full bg-slate-100 rounded-xl px-3 py-2.5 text-sm text-slate-400 outline-none"
    />
  </div>
);

// ─── Constants ────────────────────────────────────────────────────────────────
const BLUE_GRADIENT = "bg-gradient-to-br from-blue-500 to-sky-400";
function calcAge(dob: string): number {
  const birth = new Date(dob);
  const today = new Date();
  let age = today.getFullYear() - birth.getFullYear();
  const m = today.getMonth() - birth.getMonth();
  if (m < 0 || (m === 0 && today.getDate() < birth.getDate())) age--;
  return age;
}

function fmtPatientId(uuid: string): string {
  // Show first segment of UUID as display ID, e.g. "PAT-44444444"
  return `PAT-${uuid.split("-")[0].toUpperCase()}`;
}

// ─── NinetysDiagnosis ─────────────────────────────────────────────────────────

/** Map vitals state array → VitalsPayload for the API */
function buildVitalsPayload(vitals: VitalEntry[]): import("../../services/diagnosis.service").VitalsPayload {
  const get = (label: string) => vitals.find(v => v.label === label)?.value ?? "";
  const num = (s: string) => { const n = parseFloat(s); return isNaN(n) ? undefined : n; };
  const bp = get("Blood Pressure").split("/");
  return {
    blood_pressure_systolic:  num(bp[0] ?? ""),
    blood_pressure_diastolic: num(bp[1] ?? ""),
    heart_rate:      num(get("Heart Rate")),
    respiratory_rate: num(get("Respiration")),
    temperature:     num(get("Temperature")),
    temperature_unit: "Celsius",
    oxygen_saturation: num(get("SpO2")),
    blood_sugar:     num(get("Blood Sugar")),
    bmi:             num(get("BMI")),
    height:          num(get("Height")),
    height_unit:     "cm",
    weight:          num(get("Weight")),
    weight_unit:     "kg",
  };
}

const NinetysDiagnosis: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  // Fall back to seed IDs in development so the page is navigable without params.
  const patientId = searchParams.get("patient_id") || (IS_DEV ? DEV_PATIENT_ID : "");
  const doctorId  = searchParams.get("doctor_id")  || (IS_DEV ? DEV_DOCTOR_ID  : "");

  const [chiefComplaint, setChiefComplaint] = useState("");
  const [notes, setNotes] = useState("");
  const [advice, setAdvice] = useState("");
  const [followUpDate, setFollowUpDate] = useState("");
  const [labTests, setLabTests] = useState("");
  const [patient, setPatient] = useState<PatientInfo | null>(null);
  const [vitals, setVitals] = useState<VitalEntry[]>(() => VITALS.map(v => ({ ...v })));
  const [medications, setMedications] = useState<MedicationItem[]>([]);
  const [selectedDiagnoses, setSelectedDiagnoses] = useState<DiagnosisEntry[]>([]);
  const [saveStatus, setSaveStatus] = useState<"idle" | "saving" | "saved" | "queued" | "error">("idle");
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [visitId, setVisitId] = useState<string | null>(() => searchParams.get("visit_id"));
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showScribeModal, setShowScribeModal] = useState(false);
  const [showAddMedicine, setShowAddMedicine] = useState(false);
  const [toast, setToast] = useState<{ message: string; fields: string[] } | null>(null);
  const toastTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // ── Offline sync ─────────────────────────────────────────────────────────────
  const { isOnline, pending: syncPending, syncState, refreshPending } = useOfflineSync();

  // Auto-flush queued operations when app loads / browser comes back online
  useEffect(() => {
    const cleanup = setupAutoFlush(result => {
      if (result.synced > 0) refreshPending();
    });
    return cleanup;
  }, [refreshPending]);

  const showToast = useCallback((message: string, fields: string[]) => {
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    setToast({ message, fields });
    toastTimerRef.current = setTimeout(() => setToast(null), 4000);
  }, []);

  // Track saved prescription so we can update/delete it
  const prescriptionSavedMedsSnapRef = useRef<string>("");
  const savedPrescriptionIdRef = useRef<string | null>(null);

  const handleVitalUpdate = (index: number, raw: string) => {
    const validator = VITAL_VALIDATORS[index];
    const value  = validator ? validator.filter(raw) : raw;
    const status = validator ? validator.getStatus(value) : "normal" as const;
    setVitals(prev => {
      const next = prev.map((v, i) => i === index ? { ...v, value, status } : v);
      // Auto-calculate BMI when height or weight changes
      const heightIdx = next.findIndex(v => v.label === "Height");
      const weightIdx = next.findIndex(v => v.label === "Weight");
      const bmiIdx    = next.findIndex(v => v.label === "BMI");
      if (bmiIdx !== -1 && (index === heightIdx || index === weightIdx)) {
        const h = parseFloat(next[heightIdx]?.value ?? "");
        const w = parseFloat(next[weightIdx]?.value ?? "");
        const bmiVal = (!isNaN(h) && h > 0 && !isNaN(w) && w > 0)
          ? String((w / ((h / 100) ** 2)).toFixed(1))
          : "";
        const bmiValidator = VITAL_VALIDATORS[bmiIdx];
        const bmiStatus = bmiVal ? bmiValidator.getStatus(bmiVal) : "normal" as const;
        next[bmiIdx] = { ...next[bmiIdx], value: bmiVal, status: bmiStatus };
      }
      return next;
    });
  };

  // Track whether the form has been changed since mount (don't auto-save on initial load)
  const isDirtyRef = useRef(false);
  const visitIdRef = useRef<string | null>(visitId);
  visitIdRef.current = visitId;

  // ── Fetch patient info ───────────────────────────────────────────────────────
  useEffect(() => {
    if (!patientId) return;
    DiagnosisAPI.getPatient(patientId).then(setPatient).catch(() => {});
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // ── Restore form from DB when visit_id is already in the URL (e.g. after reload) ──
  useEffect(() => {
    const vid = searchParams.get("visit_id");
    if (!vid) return;

    // Restore visit + vitals
    DiagnosisAPI.getVisit(vid).then(res => {
      // reset dirty flag so auto-save doesn't fire on the restored state changes
      isDirtyRef.current = false;
      if (res.visit.chief_complaint) setChiefComplaint(res.visit.chief_complaint);
      if (res.visit.notes) setNotes(res.visit.notes);
      if (res.visit.advice) setAdvice(res.visit.advice);
      if (res.visit.follow_up_date) setFollowUpDate(res.visit.follow_up_date);
      if (res.visit.lab_tests?.length) setLabTests(res.visit.lab_tests.join(", "));
      if (res.vitals) {
        const v = res.vitals;
        setVitals(prev => prev.map(entry => {
          if (entry.label === "Heart Rate" && v.heart_rate != null) return { ...entry, value: String(v.heart_rate) };
          if (entry.label === "Temperature" && v.temperature != null) return { ...entry, value: String(v.temperature) };
          if (entry.label === "Blood Pressure") {
            const sys = v.blood_pressure_systolic;
            const dia = v.blood_pressure_diastolic;
            if (sys != null && dia != null) return { ...entry, value: `${sys}/${dia}` };
            if (sys != null) return { ...entry, value: String(sys) };
            if (dia != null) return { ...entry, value: `/${dia}` };
          }
          if (entry.label === "SpO2" && v.oxygen_saturation != null) return { ...entry, value: String(v.oxygen_saturation) };
          if (entry.label === "Respiration" && v.respiratory_rate != null) return { ...entry, value: String(v.respiratory_rate) };
          if (entry.label === "Height" && v.height != null) return { ...entry, value: String(v.height) };
          if (entry.label === "Weight" && v.weight != null) return { ...entry, value: String(v.weight) };
          if (entry.label === "BMI" && v.bmi != null) return { ...entry, value: String(v.bmi) };
          if (entry.label === "Blood Sugar" && v.blood_sugar != null) return { ...entry, value: String(v.blood_sugar) };
          return entry;
        }));
      }
    }).catch(() => { /* visit not found — start fresh */ });

    // Restore medicines from prescriptions
    DiagnosisAPI.getPrescriptions(vid).then(prescriptions => {
      isDirtyRef.current = false;
      const allMeds: MedicationItem[] = [];
      if (prescriptions.length > 0) {
        // Backend returns ordered by prescribed_at DESC, so the 0th item is the latest saved prescription draft.
        const latestRx = prescriptions[0];
        for (const med of latestRx.medications) {
          allMeds.push({
            id: Date.now() + Math.random(),
            drug_id: isUuid(med.drug_id) ? med.drug_id : undefined,
            name: med.name,
            dosage: med.dosage,
            frequency: med.frequency,
            route: med.route ?? "",
            duration: med.duration ?? "",
            quantity: med.quantity != null ? String(med.quantity) : "",
            instructions: med.instructions ?? "",
          });
        }
      }
      // Always track the latest prescription id (even if Discontinued with 0 meds)
      if (prescriptions.length > 0) {
        savedPrescriptionIdRef.current = prescriptions[0].prescription_id;
      }
      prescriptionSavedMedsSnapRef.current = JSON.stringify(allMeds);
      if (allMeds.length > 0) {
        setMedications(allMeds);
      }
    }).catch(() => { /* no prescriptions — start fresh */ });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const buildVisitPayload = useCallback(() => ({
    patient_id: patientId,
    doctor_id: doctorId,
    visit_date: new Date().toISOString(),
    visit_type: "OPD",
    chief_complaint: chiefComplaint || undefined,
    notes: notes || undefined,
    advice: advice || undefined,
    follow_up_date: followUpDate || undefined,
    lab_tests: labTests ? labTests.split(",").map(s => s.trim()).filter(Boolean) : undefined,
    vitals: buildVitalsPayload(vitals),
  }), [patientId, doctorId, chiefComplaint, notes, advice, followUpDate, labTests, vitals]);

  const doSave = useCallback(async () => {
    if (!patientId || !doctorId) return;
    setSaveStatus("saving");
    setSubmitError(null);
    try {
      let vid = visitIdRef.current;
      if (vid) {
        await DiagnosisAPI.patchVisit(vid, {
          chief_complaint: chiefComplaint || undefined,
          notes: notes || undefined,
          advice: advice || undefined,
          follow_up_date: followUpDate || undefined,
          lab_tests: labTests ? labTests.split(",").map(s => s.trim()).filter(Boolean) : undefined,
          vitals: buildVitalsPayload(vitals),
        });
      } else {
        const res = await DiagnosisAPI.createVisit(buildVisitPayload() as any);
        vid = res.visit.visit_id;
        setVisitId(vid);
        visitIdRef.current = vid;
        setSearchParams(p => { p.set("visit_id", vid!); return p; }, { replace: true });
      }

      // Sync medicines: PUT if prescription already exists, POST for first create
      if (vid && JSON.stringify(medications) !== prescriptionSavedMedsSnapRef.current) {
        const medPayload = medications.map(m => ({
          ...(isUuid(m.drug_id) ? { drug_id: m.drug_id } : {}),
          name: m.name,
          dosage: m.dosage,
          frequency: m.frequency,
          route: m.route || undefined,
          duration: m.duration || undefined,
          quantity: m.quantity ? parseInt(m.quantity, 10) : undefined,
          instructions: m.instructions || undefined,
        }));
        if (savedPrescriptionIdRef.current) {
          // Update in-place (empty list → Discontinued, preserves audit row)
          await DiagnosisAPI.updatePrescription(vid, savedPrescriptionIdRef.current, { medications: medPayload });
        } else if (medications.length > 0) {
          // First save — create the prescription
          const rx = await DiagnosisAPI.createPrescription(vid, { medications: medPayload });
          savedPrescriptionIdRef.current = rx.prescription_id;
        }
        prescriptionSavedMedsSnapRef.current = JSON.stringify(medications);
      }

      setSaveStatus("saved");
      setTimeout(() => setSaveStatus("idle"), 2000);
    } catch (err) {
      // If offline — queue the operation instead of showing an error
      if (!navigator.onLine) {
        const vid = visitIdRef.current;
        if (vid) {
          await enqueue("patch", vid, {
            chief_complaint: chiefComplaint || undefined,
            notes: notes || undefined,
            advice: advice || undefined,
            follow_up_date: followUpDate || undefined,
            lab_tests: labTests ? labTests.split(",").map(s => s.trim()).filter(Boolean) : undefined,
            vitals: buildVitalsPayload(vitals),
          } as Record<string, unknown>);
        } else {
          await enqueue("create", null, buildVisitPayload() as Record<string, unknown>);
        }
        await refreshPending();
        setSaveStatus("queued");
        setTimeout(() => setSaveStatus("idle"), 3000);
        return;
      }
      const msg = err instanceof DiagnosisApiError ? err.message : "Save failed";
      setSubmitError(msg);
      setSaveStatus("error");
      setTimeout(() => setSaveStatus("idle"), 3000);
    }
  }, [patientId, doctorId, chiefComplaint, notes, advice, followUpDate, labTests,
      vitals, medications, buildVisitPayload, refreshPending, setSearchParams]);

  // ── Debounced auto-save (1.5 s after last change) ───────────────────────────
  useEffect(() => {
    if (!isDirtyRef.current) { isDirtyRef.current = true; return; }
    const timer = setTimeout(() => { doSave(); }, 1500);
    return () => clearTimeout(timer);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chiefComplaint, notes, advice, followUpDate, labTests, vitals, medications]);

  const handleSaveDraft = () => { doSave(); };

  const handleContinue = async () => {
    if (isSubmitting) return;

    // ── Validate required fields before proceeding ────────────────────────────
    const missing: string[] = [];
    if (!chiefComplaint.trim())                         missing.push("Chief Complaint");
    if (!vitals.some(v => v.value.trim() !== ""))       missing.push("Vitals");
    if (medications.length === 0)                       missing.push("Medicines");
    if (missing.length > 0) {
      showToast("Please fill in the required fields:", missing);
      return;
    }

    setIsSubmitting(true);
    setSubmitError(null);
    try {
      let vid = visitId;
      if (!vid) {
        if (!patientId || !doctorId) { navigate("/continue-diagnosis"); return; }
        const res = await DiagnosisAPI.createVisit(buildVisitPayload() as any);
        vid = res.visit.visit_id;
        setVisitId(vid);
      } else {
        await DiagnosisAPI.patchVisit(vid, {
          chief_complaint: chiefComplaint || undefined,
          notes: notes || undefined,
          advice: advice || undefined,
          follow_up_date: followUpDate || undefined,
          lab_tests: labTests ? labTests.split(",").map(s => s.trim()).filter(Boolean) : undefined,
          vitals: buildVitalsPayload(vitals),
        });
      }
      if (JSON.stringify(medications) !== prescriptionSavedMedsSnapRef.current) {
        const medPayload = medications.map(m => ({
          ...(isUuid(m.drug_id) ? { drug_id: m.drug_id } : {}),
          name: m.name,
          dosage: m.dosage,
          frequency: m.frequency,
          route: m.route || undefined,
          duration: m.duration || undefined,
          quantity: m.quantity ? parseInt(m.quantity, 10) : undefined,
          instructions: m.instructions || undefined,
        }));
        if (savedPrescriptionIdRef.current) {
          await DiagnosisAPI.updatePrescription(vid!, savedPrescriptionIdRef.current, { medications: medPayload });
        } else if (medications.length > 0) {
          const rx = await DiagnosisAPI.createPrescription(vid!, { medications: medPayload });
          savedPrescriptionIdRef.current = rx.prescription_id;
        }
        prescriptionSavedMedsSnapRef.current = JSON.stringify(medications);
      }
      navigate(`/continue-diagnosis?visit_id=${vid}&patient_id=${patientId}&doctor_id=${doctorId}`);
    } catch (err) {
      const msg = err instanceof DiagnosisApiError ? err.message : "Submit failed";
      setSubmitError(msg);
    } finally {
      setIsSubmitting(false);
    }
  };

  const steps = [
    { label: "Vitals Recorded", done: vitals.some(v => v.value.trim() !== "") },
    { label: "Chief Complaint", done: chiefComplaint.trim().length > 0 },
    { label: "Diagnosis",       done: selectedDiagnoses.length > 0 },
    { label: "Medicines",       done: medications.length > 0 },
  ];
  const progress = Math.round((steps.filter(s => s.done).length / steps.length) * 100);

  return (
    <div className="min-h-screen bg-[#f5f5f7]">
      {/* ── Validation Toast ── */}
      {toast && (
        <div className="fixed top-5 left-1/2 -translate-x-1/2 z-[9999] flex items-start gap-3 bg-red-600 text-white px-4 py-3 rounded-2xl shadow-xl max-w-sm w-full mx-4 animate-[fadeIn_0.2s_ease]">
          <svg className="w-5 h-5 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2.5} viewBox="0 0 24 24">
            <circle cx="12" cy="12" r="10" /><line x1="12" y1="8" x2="12" y2="12" /><line x1="12" y1="16" x2="12.01" y2="16" />
          </svg>
          <div className="flex-1">
            <p className="text-sm font-semibold">{toast.message}</p>
            <ul className="mt-1 space-y-0.5">
              {toast.fields.map(f => (
                <li key={f} className="text-xs opacity-90">• {f}</li>
              ))}
            </ul>
          </div>
          <button onClick={() => setToast(null)} className="opacity-70 hover:opacity-100">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2.5} viewBox="0 0 24 24">
              <line x1="18" y1="6" x2="6" y2="18" /><line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>
      )}
      {showScribeModal && <AIScribeModal onClose={() => setShowScribeModal(false)} onApply={() => navigate(`/continue-diagnosis?visit_id=${visitId || ""}&patient_id=${patientId}&doctor_id=${doctorId}`)} />}
      {showAddMedicine && (
        <AddMedicineModal
          onClose={() => setShowAddMedicine(false)}
          onAdd={(med) => setMedications((prev) => [...prev, { ...med, id: Date.now() }])}
        />
      )}
      <Sidebar />

      {/* Content offset: desktop shifts right by sidebar width; mobile adds top space for hamburger */}
      <div className="lg:pl-[84px] min-h-screen flex flex-col p-2 sm:p-3">
      <PageContainer className="flex flex-col overflow-hidden min-h-0 flex-1">

        {/* ── Header ── */}
        <div className="px-4 pt-14 pb-3 lg:pt-3 border-b border-slate-100 flex-shrink-0">
          {/* Row 1: icon + title + Continue button */}
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className={`w-9 h-9 sm:w-11 sm:h-11 rounded-2xl flex items-center justify-center flex-shrink-0 shadow-sm ${BLUE_GRADIENT}`}>
                <IcStethoscope />
              </div>
              <h1 className="text-[15px] font-bold text-slate-900 leading-tight truncate">Diagnosis Pad</h1>
            </div>
            <button
              onClick={handleContinue}
              disabled={isSubmitting}
              className={`flex items-center gap-1.5 px-3 py-1.5 sm:px-5 sm:py-2 rounded-xl text-white text-xs sm:text-sm font-semibold shadow-sm hover:opacity-90 transition-opacity disabled:opacity-50 flex-shrink-0 ml-2 ${BLUE_GRADIENT}`}
            >
              <IcSend />{isSubmitting ? "Saving…" : "Continue"}
            </button>
          </div>

          {/* Row 2: patient details */}
          <p className="text-xs text-slate-400 mb-2 pl-[46px] sm:pl-[52px]">
            {patient
              ? `Patient: ${patient.first_name} ${patient.last_name}\u00a0•\u00a0Age: ${calcAge(patient.date_of_birth)}\u00a0•\u00a0ID: ${patient.display_id ?? fmtPatientId(patient.patient_id)}`
              : patientId ? `ID: ${fmtPatientId(patientId)}` : "Loading patient…"}
          </p>

          {/* Row 3: AI Scribe + Save Draft + offline indicator */}
          <div className="flex items-center justify-end gap-2 mb-3 flex-wrap">
            <button onClick={() => setShowScribeModal(true)} className="flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-purple-200 bg-purple-50 text-purple-600 text-xs font-medium hover:bg-purple-100 transition-colors">
              <IcSparkle />AI Scribe
            </button>
            <button
              onClick={handleSaveDraft}
              disabled={saveStatus === "saving"}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full border text-xs font-medium transition-colors disabled:opacity-50 ${
                saveStatus === "saved"
                  ? "border-emerald-300 bg-emerald-50 text-emerald-700"
                  : saveStatus === "queued"
                  ? "border-amber-300 bg-amber-50 text-amber-700"
                  : saveStatus === "error"
                  ? "border-red-300 bg-red-50 text-red-700"
                  : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              <IcSave />
              {saveStatus === "saving" ? "Saving…" : saveStatus === "saved" ? "Saved!" : saveStatus === "queued" ? "Queued" : saveStatus === "error" ? "Error" : "Save Draft"}
            </button>

            {/* Offline / sync status pill */}
            {!isOnline && (
              <span className="flex items-center gap-1 px-2.5 py-1 rounded-full bg-amber-50 border border-amber-300 text-xs font-medium text-amber-700">
                <span className="w-1.5 h-1.5 rounded-full bg-amber-500 inline-block" />
                Offline{syncPending > 0 ? ` · ${syncPending} queued` : ""}
              </span>
            )}
            {isOnline && syncState === "syncing" && (
              <span className="flex items-center gap-1 px-2.5 py-1 rounded-full bg-sky-50 border border-sky-300 text-xs font-medium text-sky-700">
                <span className="w-1.5 h-1.5 rounded-full bg-sky-500 inline-block animate-pulse" />
                Syncing…
              </span>
            )}
            {isOnline && syncState === "conflict" && (
              <span className="flex items-center gap-1 px-2.5 py-1 rounded-full bg-red-50 border border-red-300 text-xs font-medium text-red-700">
                <span className="w-1.5 h-1.5 rounded-full bg-red-500 inline-block" />
                Sync conflict
              </span>
            )}
          </div>

          {/* Error banner */}
          {submitError && (
            <div className="mb-3 px-3 py-2 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700">
              {submitError}
            </div>
          )}

          {/* Progress */}
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-medium text-slate-700">Completion Progress</span>
            <span className="text-xs font-semibold text-blue-600">{progress}%</span>
          </div>
          <div className="h-[6px] bg-slate-100 rounded-full overflow-hidden mb-2.5">
            <div className="h-full bg-slate-900 rounded-full transition-all duration-500" style={{ width: `${progress}%` }} />
          </div>
          <div className="flex items-center gap-5">
            {steps.map((step) => (
              <div key={step.label} className="flex items-center gap-1 text-xs text-slate-500">
                {step.done ? <IcCheckCircle /> : <IcInfoCircle />}
                {step.label}
              </div>
            ))}
          </div>
        </div>

        {/* ── Body ── */}
        <div className="flex flex-col xl:flex-row gap-3 flex-1 min-h-0 p-3 overflow-y-auto xl:overflow-hidden">

          {/* Left: Vitals Overview + Allergies */}
          <div className="w-full xl:w-72 xl:flex-shrink-0 xl:overflow-y-auto flex flex-col gap-3">
            <VitalsOverview vitals={vitals} onUpdate={handleVitalUpdate} />
            <AllergiesPanel patientId={patientId} />
          </div>

          {/* Center: Chief Complaint + AI Diagnostic + Clinical Notes stacked — widest column */}
          <div className="w-full xl:flex-1 flex flex-col gap-3 xl:overflow-y-auto min-w-0">
            <ChiefComplaintPanel value={chiefComplaint} onChange={setChiefComplaint} onScribeClick={() => setShowScribeModal(true)} />
            <SelectedDiagnosesPanel
              diagnoses={selectedDiagnoses}
              onRemove={(dx) => setSelectedDiagnoses((prev) => prev.filter((d) => d.icd !== dx.icd))}
            />
            <AIDiagnosticPanel
              suggestions={AI_DIAGNOSES.filter(dx => !selectedDiagnoses.some(s => s.icd === dx.icd))}
              onAdd={(dx) => setSelectedDiagnoses((prev) => [...prev, dx])}
            />
            <ClinicalNotesPanel value={notes} onChange={setNotes} />
          </div>

          {/* Right: Medicine Kits, Prescription, Lab Tests, Advice, Follow-Up */}
          <div className="w-full xl:w-72 xl:flex-shrink-0 flex flex-col gap-3 xl:overflow-y-auto">

            {/* Medicine Kits */}
            <MedicineKitsPanel />

            {/* Medicines */}
            <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-4 flex flex-col gap-3">
              <div className="flex items-center justify-between">
                <h2 className="text-[15px] font-bold text-slate-800">
                  Medicines ({medications.length})
                </h2>
                <button
                  onClick={() => setShowAddMedicine(true)}
                  className={`flex items-center gap-1.5 px-4 py-1.5 rounded-xl text-white text-sm font-semibold shadow-sm hover:opacity-90 transition-opacity ${BLUE_GRADIENT}`}
                >
                  <IcPlus />
                  Add
                </button>
              </div>

              {medications.map((med) => (
                <div key={med.id} className="border border-slate-200 rounded-xl px-4 py-3 flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="text-sm font-bold text-slate-800">{med.name} {med.dosage}</p>
                    <p className="text-xs text-slate-500 mt-0.5">
                      {[med.frequency, med.route, med.duration].filter(Boolean).join(" • ")}
                    </p>
                    {med.instructions && (
                      <p className="text-xs text-slate-400 mt-0.5 truncate">{med.instructions}</p>
                    )}
                  </div>
                  <button
                    onClick={() => setMedications((prev) => prev.filter((m) => m.id !== med.id))}
                    className="p-1 text-red-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors flex-shrink-0"
                  >
                    <IcX />
                  </button>
                </div>
              ))}
            </div>

            {/* Lab Tests */}
            <LabTestsPanel value={labTests} onChange={setLabTests} />

            {/* Advice */}
            <AdvicePanel value={advice} onChange={setAdvice} />

            {/* Follow-Up */}
            <FollowUpPanel value={followUpDate} onChange={setFollowUpDate} />

          </div>

        </div>
      </PageContainer>
      </div>
    </div>
  );
};

export default NinetysDiagnosis;
