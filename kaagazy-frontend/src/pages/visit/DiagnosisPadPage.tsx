import React, { useState } from "react";
import Sidebar from "../../components/Sidebar";

// ─── Types ────────────────────────────────────────────────────────────────────
interface VitalEntry {
  label: string;
  value: string;
  unit: string;
  icon: React.ReactNode;
  fullWidth?: boolean;
}

interface Diagnosis {
  name: string;
  icd: string;
  rationale: string;
  confidence: number;
  textColor: string;
  barColor: string;
}

interface Prescription {
  id: number;
  drug: string;
  dose: string;
  frequency: string;
  duration: string;
}

// ─── Vital icons ──────────────────────────────────────────────────────────────
const HeartIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" />
  </svg>
);
const ThermometerIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M14 14.76V3.5a2.5 2.5 0 0 0-5 0v11.26a4.5 4.5 0 1 0 5 0z" />
  </svg>
);
const PulseIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
  </svg>
);
const DropletIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z" />
  </svg>
);
const WindIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M9.59 4.59A2 2 0 1 1 11 8H2m10.59 11.41A2 2 0 1 0 14 16H2m15.73-8.27A2.5 2.5 0 1 1 19.5 12H2" />
  </svg>
);
const ScaleIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M8 12h8M12 8v8" /><circle cx="12" cy="12" r="9" />
  </svg>
);
const SyringeIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="m18 2 4 4-14 14H4v-4L18 2z" /><path d="m14.5 5.5 4 4" /><path d="M3 15 9 9" /><path d="m2.5 21.5 3-3" />
  </svg>
);

// ─── Mock data ────────────────────────────────────────────────────────────────
const VITALS: VitalEntry[] = [
  { label: "Heart Rate",     value: "72",      unit: "bpm",   icon: <HeartIcon /> },
  { label: "Temperature",    value: "98.6",    unit: "°F",    icon: <ThermometerIcon /> },
  { label: "Blood Pressure", value: "120/80",  unit: "mmHg",  icon: <PulseIcon />, fullWidth: true },
  { label: "SpO2",           value: "98",      unit: "%",     icon: <DropletIcon /> },
  { label: "Respiration",    value: "16",      unit: "/min",  icon: <WindIcon /> },
  { label: "BMI",            value: "22.4",    unit: "kg/m²", icon: <ScaleIcon /> },
  { label: "Blood Sugar",    value: "95",      unit: "mg/dL", icon: <SyringeIcon /> },
];

const AI_DIAGNOSES: Diagnosis[] = [
  {
    name: "Viral Upper Respiratory Infection",
    icd: "J06.9",
    rationale: "Fever + headache + fatigue pattern",
    confidence: 87,
    textColor: "#f59e0b",
    barColor: "#1e3a8a",
  },
  {
    name: "Tension-Type Headache",
    icd: "G44.209",
    rationale: "Persistent headache primary symptom",
    confidence: 72,
    textColor: "#f97316",
    barColor: "#f97316",
  },
];

const QUICK_KITS: { label: string; bg: string; icon: React.ReactNode }[] = [
  {
    label: "Fever Kit",
    bg: "from-orange-400 to-red-500",
    // Thermometer
    icon: (
      <svg className="w-7 h-7 text-white/90" fill="none" stroke="currentColor" strokeWidth={1.5} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
        <path d="M14 14.76V3.5a2.5 2.5 0 0 0-5 0v11.26a4.5 4.5 0 1 0 5 0z" />
      </svg>
    ),
  },
  {
    label: "Cold & Flu",
    bg: "from-blue-400 to-cyan-500",
    // Cloud with rain drops
    icon: (
      <svg className="w-7 h-7 text-white/90" fill="none" stroke="currentColor" strokeWidth={1.5} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
        <path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242" />
        <path d="M16 14v6" /><path d="M8 14v6" /><path d="M12 16v6" />
      </svg>
    ),
  },
  {
    label: "Diabetes Set",
    bg: "from-purple-400 to-fuchsia-500",
    // Syringe (Lucide)
    icon: (
      <svg className="w-7 h-7 text-white/90" fill="none" stroke="currentColor" strokeWidth={1.5} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
        <path d="m18 2 4 4" /><path d="m17 7 3-3" />
        <path d="M19 9 8.7 19.3c-1 1-2.5 1-3.4 0l-.6-.6c-1-1-1-2.5 0-3.4L15 5" />
        <path d="m9 11 4 4" /><path d="m5 19-3 3" /><path d="m14 4 6 6" />
      </svg>
    ),
  },
  {
    label: "Pain Relief",
    bg: "from-green-400 to-emerald-500",
    // Pill / capsule (Lucide)
    icon: (
      <svg className="w-7 h-7 text-white/90" fill="none" stroke="currentColor" strokeWidth={1.5} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
        <path d="m10.5 20.5 10-10a4.95 4.95 0 1 0-7-7l-10 10a4.95 4.95 0 1 0 7 7Z" />
        <path d="m8.5 8.5 7 7" />
      </svg>
    ),
  },
];

// ─── VitalCard ────────────────────────────────────────────────────────────────
const VitalCard: React.FC<{ vital: VitalEntry }> = ({ vital }) => (
  <div className={`bg-white border border-indigo-100 rounded-xl p-3 flex items-center gap-3 ${vital.fullWidth ? "col-span-2" : ""}`}>
    <div className="text-slate-600 flex-shrink-0">{vital.icon}</div>
    <div className="min-w-0">
      <div className="text-xs text-slate-600 font-medium leading-tight mb-0.5">{vital.label}</div>
      <div className="flex items-baseline gap-1">
        <span className={`font-bold text-slate-800 ${vital.fullWidth ? "text-2xl" : "text-xl"}`}>{vital.value}</span>
        <span className="text-xs font-medium text-indigo-800">{vital.unit}</span>
      </div>
    </div>
  </div>
);

// ─── DiagnosisCard ────────────────────────────────────────────────────────────
const DiagnosisCard: React.FC<{
  dx: Diagnosis;
  selected: boolean;
  onClick: () => void;
}> = ({ dx, selected, onClick }) => (
  <div
    onClick={onClick}
    className={`rounded-xl p-4 cursor-pointer transition-all border-2 ${
      selected
        ? "bg-white border-indigo-500"
        : "bg-white/60 border-transparent hover:bg-white/80"
    }`}
  >
    <div className="flex items-start justify-between mb-2">
      <div className="flex-1 min-w-0 pr-3">
        <p className="text-sm font-semibold text-slate-800 leading-snug">{dx.name}</p>
        <p className="text-xs text-slate-400 mt-0.5">
          ICD: <span className="text-slate-500">{dx.icd}</span>
        </p>
      </div>
      <div className="flex flex-col items-end gap-1 flex-shrink-0">
        <div className="flex items-center gap-1.5">
          <span className="text-sm font-bold" style={{ color: dx.textColor }}>
            {dx.confidence}%
          </span>
          <svg className="w-3.5 h-3.5 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24" style={{ color: dx.textColor }}>
            <polyline points="22 7 13.5 15.5 8.5 10.5 2 17" /><polyline points="16 7 22 7 22 13" />
          </svg>
        </div>
        <span className="text-xs font-normal" style={{ color: dx.textColor }}>
          confidence
        </span>
      </div>
    </div>
    <div className="bg-slate-100/80 rounded-lg px-2.5 py-1.5 mb-3">
      <p className="text-xs text-slate-500">{dx.rationale}</p>
    </div>
    <div className="h-1 bg-slate-200 rounded-full overflow-hidden">
      <div
        className="h-full rounded-full"
        style={{ width: `${dx.confidence}%`, backgroundColor: dx.barColor }}
      />
    </div>
  </div>
);

// ─── PrescriptionItem ─────────────────────────────────────────────────────────
const PrescriptionItem: React.FC<{
  item: Prescription;
  onRemove: (id: number) => void;
  onChange: (id: number, field: keyof Prescription, val: string) => void;
}> = ({ item, onRemove, onChange }) => (
  <div className="bg-white border border-slate-100 rounded-xl p-3 shadow-sm">
    <div className="flex items-start justify-between mb-1">
      <div>
        <p className="text-sm font-semibold text-slate-800">{item.drug}</p>
        <p className="text-xs text-slate-400">{item.dose}</p>
      </div>
      <button
        onClick={() => onRemove(item.id)}
        className="text-red-400 hover:text-red-600 text-xs ml-2 flex-shrink-0"
      >
        ✕
      </button>
    </div>
    <div className="flex gap-2 mt-2">
      <select
        value={item.frequency}
        onChange={(e) => onChange(item.id, "frequency", e.target.value)}
        className="flex-1 text-xs border border-slate-200 rounded-lg px-2 py-1.5 bg-slate-50 outline-none"
      >
        {["1x daily", "2x daily", "3x daily", "As needed"].map((o) => (
          <option key={o}>{o}</option>
        ))}
      </select>
      <select
        value={item.duration}
        onChange={(e) => onChange(item.id, "duration", e.target.value)}
        className="flex-1 text-xs border border-slate-200 rounded-lg px-2 py-1.5 bg-slate-50 outline-none"
      >
        {["3 days", "5 days", "7 days", "10 days", "14 days"].map((o) => (
          <option key={o}>{o}</option>
        ))}
      </select>
    </div>
  </div>
);

// ─── Panel section wrapper ────────────────────────────────────────────────────
const PanelSection: React.FC<{ icon: React.ReactNode; title: string; children: React.ReactNode }> = ({
  icon, title, children,
}) => (
  <div className="bg-white border border-slate-100 rounded-xl p-3 shadow-sm">
    <div className="flex items-center gap-2 mb-2">
      <span className="text-slate-400">{icon}</span>
      <span className="text-sm font-medium text-slate-700">{title}</span>
    </div>
    {children}
  </div>
);

// ─── DiagnosisPadPage ─────────────────────────────────────────────────────────
const DiagnosisPadPage: React.FC = () => {
  const [chiefComplaint, setChiefComplaint] = useState(
    "Persistent headache, mild fever, fatigue"
  );
  const [selectedDx, setSelectedDx] = useState<number>(1);
  const [clinicalNotes, setClinicalNotes] = useState("");
  const [drugSearch, setDrugSearch] = useState("");
  const [prescriptions, setPrescriptions] = useState<Prescription[]>([
    { id: 1, drug: "Paracetamol", dose: "500mg", frequency: "1x daily", duration: "5 days" },
  ]);
  const [investigations, setInvestigations] = useState("CBC, Blood Sugar, etc.");
  const [advice, setAdvice] = useState("Rest, hydration, avoid cold beverages");
  const [followUp, setFollowUp] = useState("");
  const [activeTab, setActiveTab] = useState<"90s" | "new" | "history">("90s");

  const addPrescription = () => {
    const drug = drugSearch.trim();
    if (!drug) return;
    setPrescriptions((prev) => [
      ...prev,
      { id: Date.now(), drug, dose: "", frequency: "1x daily", duration: "5 days" },
    ]);
    setDrugSearch("");
  };

  const removePrescription = (id: number) => {
    setPrescriptions((prev) => prev.filter((p) => p.id !== id));
  };

  const updatePrescription = (id: number, field: keyof Prescription, val: string) => {
    setPrescriptions((prev) =>
      prev.map((p) => (p.id === id ? { ...p, [field]: val } : p))
    );
  };

  return (
    <div className="flex h-screen bg-surface-muted p-3 gap-3 overflow-hidden">
      <Sidebar />

      {/* ── Main card ── */}
      <div className="flex-1 bg-white rounded-2xl shadow-card flex flex-col overflow-hidden">

          {/* ── Top bar ── */}
          <div className="flex items-center gap-2 px-5 py-3 border-b border-border flex-shrink-0">
            <button
              onClick={() => setActiveTab("90s")}
              className={`text-xs font-semibold px-4 py-1.5 rounded-full transition ${
                activeTab === "90s"
                  ? "bg-blue-500 text-white"
                  : "border border-slate-200 text-slate-600 hover:bg-slate-50"
              }`}
            >
              90s Mode
            </button>
            <button
              onClick={() => setActiveTab("new")}
              className={`text-xs font-semibold px-4 py-1.5 rounded-full border transition ${
                activeTab === "new"
                  ? "border-slate-300 text-slate-800 bg-slate-100"
                  : "border-slate-200 text-slate-700 hover:bg-slate-50"
              }`}
            >
              New Visit
            </button>
            <button
              onClick={() => setActiveTab("history")}
              className={`text-xs font-semibold px-4 py-1.5 rounded-full border transition ${
                activeTab === "history"
                  ? "border-slate-300 text-slate-800 bg-slate-100"
                  : "border-slate-200 text-slate-700 hover:bg-slate-50"
              }`}
            >
              History
            </button>
            <button className="text-slate-400 text-lg leading-none px-1">+</button>

            {/* Center: New button */}
            <div className="flex-1 flex justify-center">
              <button className="flex items-center gap-1.5 border border-slate-200 text-slate-600 text-sm px-5 py-1.5 rounded-full hover:bg-slate-50 transition">
                <span className="text-base leading-none">+</span> New
              </button>
            </div>

            {/* Avatar */}
            <div className="w-8 h-8 rounded-full bg-slate-200 flex-shrink-0" />
          </div>

          {/* ── 3-column content ── */}
          <div className="flex-1 flex overflow-hidden">

            {/* ── Left: Vitals panel ── */}
            <div className="w-72 flex flex-col flex-shrink-0 overflow-y-auto p-4 gap-3">
              <div className="flex items-center justify-between">
                <button className="w-6 h-6 flex items-center justify-center rounded-full text-slate-400 hover:bg-slate-100 transition text-lg leading-none">
                  +
                </button>
                <button className="text-xs border border-slate-200 text-slate-500 px-3 py-1 rounded-full hover:bg-slate-50 transition">
                  All Normal
                </button>
              </div>

              <div className="grid grid-cols-2 gap-2">
                {VITALS.map((v) => (
                  <VitalCard key={v.label} vital={v} />
                ))}
              </div>

              {/* Add vital */}
              <button className="text-slate-300 text-2xl font-light text-center hover:text-slate-400 transition py-1">
                +
              </button>
            </div>

            {/* ── Center panel ── */}
            <div className="flex-1 flex flex-col overflow-y-auto p-4 gap-4">

              {/* Chief Complaint */}
              <div className="bg-white rounded-xl border border-slate-100 p-4">
                <div className="flex items-center gap-2 mb-3">
                  <svg className="w-4 h-4 text-slate-400" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" viewBox="0 0 24 24">
                    <circle cx="11" cy="11" r="8" /><path d="m21 21-4.35-4.35" />
                  </svg>
                  <span className="text-sm font-semibold text-slate-800">Chief Complaint &amp; Symptoms</span>
                </div>
                <div className="flex items-center gap-2 bg-slate-100 rounded-xl px-3 py-2.5">
                  <input
                    type="text"
                    value={chiefComplaint}
                    onChange={(e) => setChiefComplaint(e.target.value)}
                    placeholder="Persistent headache, mild fever, fatigue"
                    className="flex-1 bg-transparent text-sm text-slate-700 outline-none placeholder:text-slate-400"
                  />
                  {/* Mic icon */}
                  <button className="w-8 h-8 rounded-full bg-white flex items-center justify-center text-indigo-500 shadow-sm hover:bg-indigo-50 transition flex-shrink-0">
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                      <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
                      <path d="M19 10v2a7 7 0 0 1-14 0v-2" /><line x1="12" y1="19" x2="12" y2="23" /><line x1="8" y1="23" x2="16" y2="23" />
                    </svg>
                  </button>
                </div>
              </div>

              {/* AI Diagnostic Suggestions */}
              <div className="rounded-xl bg-gradient-to-br from-blue-50 via-cyan-50 to-slate-50 border border-blue-100 p-4 flex flex-col gap-3">
                <div className="flex items-center gap-2">
                  {/* Brain SVG — flat stroke, matches Figma */}
                  <svg className="w-5 h-5 text-pink-500 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                    <path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96-.44 2.5 2.5 0 0 1-2.96-3.08 3 3 0 0 1-.34-5.58 2.5 2.5 0 0 1 1.32-4.24 2.5 2.5 0 0 1 1.98-3A2.5 2.5 0 0 1 9.5 2Z" />
                    <path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96-.44 2.5 2.5 0 0 0 2.96-3.08 3 3 0 0 0 .34-5.58 2.5 2.5 0 0 0-1.32-4.24 2.5 2.5 0 0 0-1.98-3A2.5 2.5 0 0 0 14.5 2Z" />
                  </svg>
                  <span className="text-sm font-semibold text-slate-800">AI Diagnostic Suggestions</span>
                  <span className="ml-1 text-xs font-semibold text-white px-2.5 py-0.5 rounded-full bg-pink-500">
                    Powered by ML
                  </span>
                </div>
                <div className="flex flex-col gap-2">
                  {AI_DIAGNOSES.map((dx, i) => (
                    <DiagnosisCard
                      key={dx.icd}
                      dx={dx}
                      selected={selectedDx === i}
                      onClick={() => setSelectedDx(i)}
                    />
                  ))}
                </div>
              </div>

              {/* Clinical Notes */}
              <div className="bg-slate-50 rounded-xl p-4">
                <div className="flex items-center gap-2 mb-3">
                  <svg className="w-4 h-4 text-slate-400" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                    <polyline points="14 2 14 8 20 8" />
                  </svg>
                  <span className="text-xs text-slate-400">Clinical Notes</span>
                  <button className="text-xs font-medium text-indigo-500 hover:text-indigo-700">
                    Voice Input
                  </button>
                </div>
                <textarea
                  rows={4}
                  value={clinicalNotes}
                  onChange={(e) => setClinicalNotes(e.target.value)}
                  placeholder="Additional observations, treatment plan, patient education..."
                  className="w-full bg-transparent text-sm text-slate-700 outline-none resize-none placeholder:text-slate-300"
                />
              </div>
            </div>

            {/* ── Right: Prescription panel ── */}
            <div className="w-80 flex flex-col flex-shrink-0 overflow-y-auto p-4 gap-3">

              {/* Quick kits */}
              <div className="grid grid-cols-2 gap-2">
                {QUICK_KITS.map((kit) => (
                  <button
                    key={kit.label}
                    className={`bg-gradient-to-br ${kit.bg} rounded-xl p-3 text-left text-white hover:opacity-90 transition`}
                  >
                    <div className="mb-1.5">{kit.icon}</div>
                    <div className="text-xs font-semibold">{kit.label}</div>
                  </button>
                ))}
              </div>

              {/* Add Medication */}
              <PanelSection
                icon={
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                    <path d="m18.5 2-10 10a4 4 0 0 0 5.66 5.66L24.16 7.66A4 4 0 0 0 18.5 2z" />
                    <path d="m5 12-3 3a4 4 0 0 0 5.66 5.66L11 17.66" />
                    <path d="m12 12 2 2" />
                  </svg>
                }
                title="Add Medication"
              >
                <div className="flex gap-1.5">
                  <input
                    type="text"
                    value={drugSearch}
                    onChange={(e) => setDrugSearch(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && addPrescription()}
                    placeholder="Search drug name..."
                    className="flex-1 text-xs border border-slate-200 rounded-lg px-3 py-2 outline-none focus:border-indigo-300 bg-slate-50"
                  />
                  <button
                    onClick={addPrescription}
                    className="w-8 h-8 rounded-lg bg-slate-800 text-white flex items-center justify-center hover:bg-slate-700 transition flex-shrink-0 text-lg leading-none"
                  >
                    +
                  </button>
                </div>
              </PanelSection>

              {/* Prescriptions */}
              {prescriptions.length > 0 && (
                <div>
                  <p className="text-xs text-slate-500 font-medium mb-2">
                    Prescription ({prescriptions.length})
                  </p>
                  <div className="flex flex-col gap-2">
                    {prescriptions.map((p) => (
                      <PrescriptionItem
                        key={p.id}
                        item={p}
                        onRemove={removePrescription}
                        onChange={updatePrescription}
                      />
                    ))}
                  </div>
                </div>
              )}

              {/* Investigations */}
              <PanelSection
                icon={
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                    <path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z" />
                    <polyline points="14 2 14 8 20 8" />
                    <line x1="16" y1="13" x2="8" y2="13" />
                    <line x1="16" y1="17" x2="8" y2="17" />
                    <line x1="10" y1="9" x2="8" y2="9" />
                  </svg>
                }
                title="Investigations"
              >
                <input
                  type="text"
                  value={investigations}
                  onChange={(e) => setInvestigations(e.target.value)}
                  className="w-full text-xs border-0 bg-slate-50 rounded-lg px-3 py-2 outline-none text-slate-600"
                />
              </PanelSection>

              {/* Advice & Instructions */}
              <PanelSection
                icon={
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                    <polyline points="14 2 14 8 20 8" />
                    <line x1="9" y1="13" x2="15" y2="13" />
                    <line x1="9" y1="17" x2="13" y2="17" />
                  </svg>
                }
                title="Advice & Instructions"
              >
                <textarea
                  rows={2}
                  value={advice}
                  onChange={(e) => setAdvice(e.target.value)}
                  className="w-full text-xs border-0 bg-slate-50 rounded-lg px-3 py-2 outline-none resize-none text-slate-600"
                />
              </PanelSection>

              {/* Follow-Up Date */}
              <PanelSection
                icon={
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                    <rect x="3" y="4" width="18" height="18" rx="2" />
                    <path d="M16 2v4M8 2v4M3 10h18" />
                  </svg>
                }
                title="Follow-Up Date"
              >
                <input
                  type="date"
                  value={followUp}
                  onChange={(e) => setFollowUp(e.target.value)}
                  className="w-full text-xs border-0 bg-slate-50 rounded-lg px-3 py-2 outline-none text-slate-600"
                />
              </PanelSection>
            </div>

          </div>
        </div>
    </div>
  );
};

export default DiagnosisPadPage;
