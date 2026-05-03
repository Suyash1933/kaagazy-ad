import React, { useState, useEffect, useCallback, useRef } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import Sidebar from "../../components/Sidebar";
import PageContainer from "../../components/PageContainer";
import { DEV_DOCTOR_ID, DEV_PATIENT_ID, IS_DEV } from "../../constants";
import { DiagnosisAPI, PatientInfo } from "../../services/diagnosis.service";
import { SoapAPI, SoapApiError, UserInfo } from "../../services/soap.service";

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
  avatarBg: string;
  accentField: string;
  accentRing: string;
  vitalCardBg?: string;
  statusDot?: Record<VitalStatus, string>;
}

// ─── Section themes ────────────────────────────────────────────────────────────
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
    statusDot: { normal: "bg-green-400", warning: "bg-yellow-400", critical: "bg-red-400" },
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

const INITIAL_SOAP: SoapNote = {
  chiefComplaint: "", hpi: "", ros: "",
  physicalExam: "", labResults: "",
  primaryDx: "", differentialDx: "", clinicalImpression: "",
  medications: "", procedures: "", followUp: "", patientEducation: "", referrals: "",
};

// ─── Helpers ─────────────────────────────────────────────────────────────────
function calcAge(dob: string): number {
  const birth = new Date(dob);
  const today = new Date();
  let age = today.getFullYear() - birth.getFullYear();
  const m = today.getMonth() - birth.getMonth();
  if (m < 0 || (m === 0 && today.getDate() < birth.getDate())) age--;
  return age;
}

function vitalStatus(label: string, value: number): VitalStatus {
  if (label === "Heart Rate") return value < 60 || value > 100 ? "warning" : "normal";
  if (label === "Blood Pressure (Systolic)") return value > 140 ? "critical" : value > 120 ? "warning" : "normal";
  if (label === "Temperature") return value > 38 ? "warning" : value > 39 ? "critical" : "normal";
  if (label === "Oxygen Saturation") return value < 95 ? "critical" : value < 98 ? "warning" : "normal";
  return "normal";
}

// ─── Sub-components ──────────────────────────────────────────────────────────
const Field: React.FC<{
  label: string; value: string; onChange: (v: string) => void;
  multiline?: boolean; rows?: number; accent?: boolean; theme?: SectionTheme;
}> = ({ label, value, onChange, multiline = true, rows = 3, accent = false, theme }) => {
  const base = "w-full rounded-lg border px-3 py-2.5 text-sm text-text outline-none focus:ring-1 transition resize-none";
  const style = accent && theme ? `${theme.accentField} ${theme.accentRing}` : "bg-white border-slate-200 focus:border-brand focus:ring-brand";
  return (
    <div className="flex flex-col gap-1 mb-3 last:mb-0">
      <label className="text-sm text-slate-500">{label}</label>
      {multiline
        ? <textarea rows={rows} value={value} onChange={e => onChange(e.target.value)} className={`${base} ${style}`} />
        : <input type="text" value={value} onChange={e => onChange(e.target.value)} className={`${base} ${style}`} />}
    </div>
  );
};

const SectionHeader: React.FC<{ letter: string; theme: SectionTheme; title: string; subtitle: string }> = ({ letter, theme, title, subtitle }) => (
  <div className="flex items-start gap-3 mb-5">
    <div className={`w-9 h-9 rounded-full flex items-center justify-center text-white font-bold text-sm flex-shrink-0 ${theme.avatarBg}`}>{letter}</div>
    <div>
      <h2 className="text-base font-semibold text-text">{title}</h2>
      <p className="text-sm text-slate-500">{subtitle}</p>
    </div>
  </div>
);

const VitalCard: React.FC<{ vital: VitalSign }> = ({ vital }) => {
  const dots: Record<VitalStatus, string> = { normal: "bg-green-400", warning: "bg-yellow-400", critical: "bg-red-400" };
  const vals: Record<VitalStatus, string> = { normal: "text-green-700", warning: "text-yellow-700", critical: "text-red-700" };
  return (
    <div className="bg-green-50 rounded-xl p-3 border border-green-100">
      <div className="flex items-center gap-1.5 mb-1.5">
        <span className={`w-2 h-2 rounded-full flex-shrink-0 ${dots[vital.status]}`} />
        <span className="text-xs text-slate-500 leading-tight">{vital.label}</span>
      </div>
      <span className={`text-lg font-semibold ${vals[vital.status]}`}>{vital.value}</span>
      <span className="text-xs text-slate-400 ml-1">{vital.unit}</span>
    </div>
  );
};

// ─── Main Component ────────────────────────────────────────────────────────────
const SoapDiagnosisPad: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  // visit_id has no dev fallback — SOAP note cannot be saved without a real visit.
  const visitId   = searchParams.get("visit_id")   ?? "";
  const patientId = searchParams.get("patient_id") || (IS_DEV ? DEV_PATIENT_ID : "");
  const doctorId  = searchParams.get("doctor_id")  || (IS_DEV ? DEV_DOCTOR_ID  : "");

  const [soap, setSoap] = useState<SoapNote>(INITIAL_SOAP);
  const [vitals, setVitals] = useState<VitalSign[]>([]);
  const [patient, setPatient] = useState<PatientInfo | null>(null);
  const [doctor, setDoctor] = useState<UserInfo | null>(null);
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [saveStatus, setSaveStatus] = useState<"idle" | "saving" | "saved" | "error">("idle");
  const [loading, setLoading] = useState(true);
  const isDirtyRef = useRef(false);
  const visitIdRef = useRef(visitId);
  const soapRef = useRef<SoapNote>(INITIAL_SOAP);
  useEffect(() => { visitIdRef.current = visitId; }, [visitId]);
  useEffect(() => { soapRef.current = soap; }, [soap]);

  // Online / offline
  useEffect(() => {
    const on = () => setIsOnline(true);
    const off = () => setIsOnline(false);
    window.addEventListener("online", on);
    window.addEventListener("offline", off);
    return () => { window.removeEventListener("online", on); window.removeEventListener("offline", off); };
  }, []);

  // Load all data on mount
  useEffect(() => {
    if (!visitId || !patientId || !doctorId) { setLoading(false); return; }

    const loadData = async () => {
      try {
        const [visitRes, patientRes, doctorRes] = await Promise.all([
          DiagnosisAPI.getVisit(visitId),
          DiagnosisAPI.getPatient(patientId),
          SoapAPI.getUser(doctorId),
        ]);

        setPatient(patientRes);
        setDoctor(doctorRes);

        // Map vitals from DB
        if (visitRes.vitals) {
          const v = visitRes.vitals;
          const built: VitalSign[] = [];
          if (v.blood_pressure_systolic && v.blood_pressure_diastolic)
            built.push({ label: "Blood Pressure", value: `${v.blood_pressure_systolic}/${v.blood_pressure_diastolic}`, unit: "mmHg", status: v.blood_pressure_systolic > 140 ? "critical" : v.blood_pressure_systolic > 120 ? "warning" : "normal" });
          if (v.heart_rate)
            built.push({ label: "Heart Rate", value: `${v.heart_rate}`, unit: "bpm", status: vitalStatus("Heart Rate", v.heart_rate) });
          if (v.temperature)
            built.push({ label: "Temperature", value: `${v.temperature}`, unit: "°C", status: vitalStatus("Temperature", Number(v.temperature)) });
          if (v.respiratory_rate)
            built.push({ label: "Respiratory Rate", value: `${v.respiratory_rate}`, unit: "/min", status: "normal" });
          if (v.oxygen_saturation)
            built.push({ label: "SpO2", value: `${v.oxygen_saturation}`, unit: "%", status: vitalStatus("Oxygen Saturation", v.oxygen_saturation) });
          if (v.bmi)
            built.push({ label: "BMI", value: `${v.bmi}`, unit: "kg/m²", status: "normal" });
          if (v.blood_sugar)
            built.push({ label: "Blood Sugar", value: `${v.blood_sugar}`, unit: "mg/dL", status: Number(v.blood_sugar) > 140 ? "warning" : "normal" });
          setVitals(built);
        }

        // Try to load existing SOAP note
        try {
          const noteRes = await SoapAPI.getNote(visitId);
          setSoap({
            chiefComplaint: noteRes.chief_complaint || "",
            hpi: noteRes.hpi || "",
            ros: noteRes.ros || "",
            physicalExam: noteRes.physical_exam || "",
            labResults: noteRes.lab_results || "",
            primaryDx: noteRes.primary_dx || "",
            differentialDx: noteRes.differential_dx || "",
            clinicalImpression: noteRes.clinical_impression || "",
            medications: noteRes.medications_text || "",
            procedures: noteRes.procedures || "",
            followUp: noteRes.follow_up || "",
            patientEducation: noteRes.patient_education || "",
            referrals: noteRes.referrals || "",
          });
        } catch (e) {
          if (!(e instanceof SoapApiError && e.statusCode === 404)) throw e;
          // No SOAP note yet — start with blank form
        }
      } catch (_) { /* silent — show empty form */ } finally {
        setLoading(false);
        isDirtyRef.current = false;
      }
    };
    loadData();
  }, [visitId, patientId, doctorId]);

  // Mark dirty on any change after initial load
  useEffect(() => {
    if (!loading) isDirtyRef.current = true;
  }, [soap, loading]);

  const saveDraft = useCallback(async () => {
    const vid = visitIdRef.current;
    const s = soapRef.current;
    if (!vid) return;
    setSaveStatus("saving");
    try {
      await SoapAPI.upsertNote(vid, {
        chief_complaint: s.chiefComplaint || undefined,
        hpi: s.hpi || undefined,
        ros: s.ros || undefined,
        physical_exam: s.physicalExam || undefined,
        lab_results: s.labResults || undefined,
        primary_dx: s.primaryDx || undefined,
        differential_dx: s.differentialDx || undefined,
        clinical_impression: s.clinicalImpression || undefined,
        medications_text: s.medications || undefined,
        procedures: s.procedures || undefined,
        follow_up: s.followUp || undefined,
        patient_education: s.patientEducation || undefined,
        referrals: s.referrals || undefined,
      });
      setSaveStatus("saved");
      isDirtyRef.current = false;
      setTimeout(() => setSaveStatus(prev => prev === "saved" ? "idle" : prev), 2000);
    } catch {
      setSaveStatus("error");
      setTimeout(() => setSaveStatus(prev => prev === "error" ? "idle" : prev), 3000);
    }
  }, []); // stable — reads via refs

  // Debounce auto-save: 1.5s after last change
  useEffect(() => {
    if (!isDirtyRef.current) return;
    const timer = setTimeout(() => { if (isDirtyRef.current) saveDraft(); }, 1500);
    return () => clearTimeout(timer);
  }, [soap, saveDraft]);

  const set = (key: keyof SoapNote) => (val: string) => setSoap(prev => ({ ...prev, [key]: val }));

  // ── PDF Export ───────────────────────────────────────────────────────────────
  const handleExportPdf = () => {
    const patientName = patient ? `${patient.first_name} ${patient.last_name}` : "—";
    const age = patient?.date_of_birth ? calcAge(patient.date_of_birth) : "—";
    const gender = patient?.gender ?? "—";
    const doctorName = doctor ? `Dr. ${doctor.first_name} ${doctor.last_name}` : "—";
    const date = new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });
    const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

    const vitalRows = vitals.map(v => `<tr><td>${v.label}</td><td>${v.value} ${v.unit}</td></tr>`).join("");

    const soapHtml = `
      <html><head><title>SOAP Note</title><style>
        body { font-family: 'Segoe UI', Arial, sans-serif; margin: 0; padding: 32px; color: #111; font-size: 13px; }
        .header { border-bottom: 2px solid #3b82f6; padding-bottom: 16px; margin-bottom: 24px; }
        .patient-name { font-size: 22px; font-weight: 700; margin: 0 0 4px; }
        .meta { color: #555; font-size: 12px; }
        .meta-right { float: right; text-align: right; color: #555; font-size: 12px; }
        .section { margin-bottom: 20px; break-inside: avoid; }
        .section-title { font-size: 14px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; padding: 6px 12px; border-radius: 6px; margin-bottom: 10px; }
        .s-title { background: #dbeafe; color: #1d4ed8; }
        .o-title { background: #d1fae5; color: #065f46; }
        .a-title { background: #fef3c7; color: #92400e; }
        .p-title { background: #ede9fe; color: #5b21b6; }
        .field { margin-bottom: 8px; }
        .field-label { font-size: 11px; color: #6b7280; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 2px; }
        .field-value { padding: 6px 10px; background: #f9fafb; border-radius: 4px; min-height: 20px; white-space: pre-wrap; }
        table { width: 100%; border-collapse: collapse; font-size: 12px; }
        table td { padding: 4px 8px; border: 1px solid #e5e7eb; }
        table td:first-child { color: #6b7280; width: 50%; }
        .footer { margin-top: 40px; border-top: 1px solid #e5e7eb; padding-top: 12px; font-size: 11px; color: #9ca3af; display: flex; justify-content: space-between; }
        @media print { body { padding: 20px; } }
      </style></head><body>
        <div class="header">
          <div class="meta-right">
            <div>${date}</div>
            <div>${time}</div>
            <div>${doctorName}</div>
          </div>
          <div class="patient-name">${patientName}</div>
          <div class="meta">${age} years • ${gender}${patient?.contact_number ? " • " + patient.contact_number : ""}</div>
        </div>

        <div class="section">
          <div class="section-title s-title">S — Subjective</div>
          ${soap.chiefComplaint ? `<div class="field"><div class="field-label">Chief Complaint</div><div class="field-value">${soap.chiefComplaint}</div></div>` : ""}
          ${soap.hpi ? `<div class="field"><div class="field-label">History of Present Illness</div><div class="field-value">${soap.hpi}</div></div>` : ""}
          ${soap.ros ? `<div class="field"><div class="field-label">Review of Systems</div><div class="field-value">${soap.ros}</div></div>` : ""}
        </div>

        <div class="section">
          <div class="section-title o-title">O — Objective</div>
          ${vitals.length > 0 ? `<div class="field"><div class="field-label">Vital Signs</div><table>${vitalRows}</table></div>` : ""}
          ${soap.physicalExam ? `<div class="field"><div class="field-label">Physical Examination</div><div class="field-value">${soap.physicalExam}</div></div>` : ""}
          ${soap.labResults ? `<div class="field"><div class="field-label">Lab Results & Diagnostics</div><div class="field-value">${soap.labResults}</div></div>` : ""}
        </div>

        <div class="section">
          <div class="section-title a-title">A — Assessment</div>
          ${soap.primaryDx ? `<div class="field"><div class="field-label">Primary Diagnosis</div><div class="field-value">${soap.primaryDx}</div></div>` : ""}
          ${soap.differentialDx ? `<div class="field"><div class="field-label">Differential Diagnosis</div><div class="field-value">${soap.differentialDx}</div></div>` : ""}
          ${soap.clinicalImpression ? `<div class="field"><div class="field-label">Clinical Impression</div><div class="field-value">${soap.clinicalImpression}</div></div>` : ""}
        </div>

        <div class="section">
          <div class="section-title p-title">P — Plan</div>
          ${soap.medications ? `<div class="field"><div class="field-label">Medications Prescribed</div><div class="field-value">${soap.medications}</div></div>` : ""}
          ${soap.procedures ? `<div class="field"><div class="field-label">Procedures & Tests Ordered</div><div class="field-value">${soap.procedures}</div></div>` : ""}
          ${soap.followUp ? `<div class="field"><div class="field-label">Follow-up Instructions</div><div class="field-value">${soap.followUp}</div></div>` : ""}
          ${soap.patientEducation ? `<div class="field"><div class="field-label">Patient Education</div><div class="field-value">${soap.patientEducation}</div></div>` : ""}
          ${soap.referrals ? `<div class="field"><div class="field-label">Referrals</div><div class="field-value">${soap.referrals}</div></div>` : ""}
        </div>

        <div class="footer">
          <span>Generated by SwasthiQ EMR</span>
          <span>Visit ID: ${visitId || "—"}</span>
        </div>
      </body></html>
    `;

    const win = window.open("", "_blank", "width=800,height=900");
    if (!win) return;
    win.document.write(soapHtml);
    win.document.close();
    win.focus();
    setTimeout(() => { win.print(); }, 500);
  };

  const patientName = patient ? `${patient.first_name} ${patient.last_name}` : "—";
  const patientAge = patient?.date_of_birth ? calcAge(patient.date_of_birth) : "—";
  const doctorName = doctor ? `Dr. ${doctor.first_name} ${doctor.last_name}` : "—";

  return (
    <div className="min-h-screen bg-[#f5f5f7] flex gap-3 p-3">
      <Sidebar />
      <PageContainer className="flex flex-col overflow-hidden min-h-0">

        {/* ── Header ── */}
        <header className="bg-white border-b border-border flex items-center gap-3 px-5 py-3 flex-shrink-0">
          <button onClick={async () => { if (isDirtyRef.current) await saveDraft(); navigate(`/90sdiagnosis?patient_id=${patientId}&doctor_id=${doctorId}&visit_id=${visitId}`); }} className="w-8 h-8 flex items-center justify-center rounded-full bg-slate-100 hover:bg-slate-200 transition text-slate-500 flex-shrink-0">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
            </svg>
          </button>

          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <span className="text-sm font-semibold text-text truncate">SOAP Note – Draft</span>
              <span className="flex items-center gap-1 text-xs text-white font-medium px-2.5 py-0.5 rounded-full flex-shrink-0"
                style={{ background: "linear-gradient(135deg, #f472b6, #a855f7)" }}>✦ AI Generated</span>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">Auto-generated from consultation recording</p>
          </div>

          {!isOnline && (
            <span className="text-xs bg-yellow-500 text-black px-2 py-0.5 rounded-full font-medium flex-shrink-0">Offline</span>
          )}

          <button className="flex items-center gap-1.5 text-xs border border-slate-200 text-slate-600 px-3 py-1.5 rounded-lg hover:bg-slate-50 transition flex-shrink-0">
            <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.232 5.232l3.536 3.536M9 13l6.5-6.5a2 2 0 012.828 2.828L11.828 15.828a4 4 0 01-1.414.94l-3 1 1-3a4 4 0 01.94-1.414z" />
            </svg>
            Edit Note
          </button>

          <button
            onClick={saveDraft}
            disabled={saveStatus === "saving" || !visitId}
            className="flex items-center gap-1.5 text-xs text-white px-3 py-1.5 rounded-lg disabled:opacity-50 transition flex-shrink-0"
            style={{ background: "linear-gradient(135deg, #22d3ee, #3b82f6)" }}
          >
            <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-3m-1 4l-3 3m0 0l-3-3m3 3V4" />
            </svg>
            {saveStatus === "saving" ? "Saving…" : saveStatus === "saved" ? "Saved ✓" : saveStatus === "error" ? "Error" : "Save Draft"}
          </button>

          <button className="p-1.5 hover:bg-slate-100 rounded-lg text-slate-400 transition flex-shrink-0">
            <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24">
              <circle cx="5" cy="12" r="1.5" /><circle cx="12" cy="12" r="1.5" /><circle cx="19" cy="12" r="1.5" />
            </svg>
          </button>
        </header>

        {/* ── Patient info ── */}
        <div className="bg-white border-b border-border px-6 py-4 flex items-center gap-4 flex-shrink-0">
          <div className="w-11 h-11 rounded-full bg-gradient-to-br from-cyan-400 to-blue-500 flex items-center justify-center text-white flex-shrink-0">
            <svg viewBox="0 0 24 24" className="w-5 h-5 fill-white" aria-hidden="true">
              <circle cx="12" cy="8" r="4" />
              <path d="M4 20c0-4 3.6-7 8-7s8 3 8 7" />
            </svg>
          </div>
          <div className="flex-1 min-w-0">
            <div className="text-sm font-semibold text-text">{loading ? "Loading…" : patientName}</div>
            <div className="text-xs text-slate-500 leading-relaxed">
              {patientAge} years •<br />{patient?.gender ?? "—"}
            </div>
          </div>
          <div className="hidden md:flex items-center gap-5 text-xs text-slate-500 flex-shrink-0">
            <span className="flex items-center gap-1.5">
              <svg className="w-3.5 h-3.5 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <rect x="3" y="4" width="18" height="18" rx="2" strokeWidth={1.8} /><path strokeWidth={1.8} d="M16 2v4M8 2v4M3 10h18" />
              </svg>
              {new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" })}
            </span>
            <span className="flex items-center gap-1.5">
              <svg className="w-3.5 h-3.5 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <circle cx="12" cy="12" r="9" strokeWidth={1.8} /><path strokeWidth={1.8} strokeLinecap="round" d="M12 7v5l3 3" />
              </svg>
              {new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
            </span>
            <span className="flex items-center gap-1.5">
              <svg className="w-3.5 h-3.5 text-slate-400" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
              </svg>
              {loading ? "—" : doctorName}
            </span>
          </div>
        </div>

        {/* ── SOAP Content ── */}
        <div className="flex-1 overflow-y-auto">
          <div className="px-6 py-5 space-y-5 pb-8">

            {/* S – Subjective */}
            <div className="bg-white rounded-2xl shadow-card p-6">
              <SectionHeader letter="S" theme={THEMES.S} title="Subjective" subtitle="Patient's reported symptoms and history" />
              <Field label="Chief Complaint" value={soap.chiefComplaint} onChange={set("chiefComplaint")} multiline={false} accent theme={THEMES.S} />
              <Field label="History of Present Illness (HPI)" value={soap.hpi} onChange={set("hpi")} rows={4} />
              <Field label="Review of Systems (ROS)" value={soap.ros} onChange={set("ros")} rows={3} />
            </div>

            {/* O – Objective */}
            <div className="bg-white rounded-2xl shadow-card p-6">
              <SectionHeader letter="O" theme={THEMES.O} title="Objective" subtitle="Clinical findings and measurements" />
              {vitals.length > 0 && (
                <>
                  <p className="text-sm text-slate-500 mb-2">Vital Signs</p>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 mb-5">
                    {vitals.map(v => <VitalCard key={v.label} vital={v} />)}
                  </div>
                </>
              )}
              <Field label="Physical Examination" value={soap.physicalExam} onChange={set("physicalExam")} rows={4} accent theme={THEMES.O} />
              <Field label="Lab Results & Diagnostics" value={soap.labResults} onChange={set("labResults")} rows={3} />
            </div>

            {/* A – Assessment */}
            <div className="bg-white rounded-2xl shadow-card p-6">
              <SectionHeader letter="A" theme={THEMES.A} title="Assessment" subtitle="Clinical diagnosis and interpretation" />
              <Field label="Primary Diagnosis" value={soap.primaryDx} onChange={set("primaryDx")} multiline={false} accent theme={THEMES.A} />
              <Field label="Differential Diagnosis" value={soap.differentialDx} onChange={set("differentialDx")} rows={3} />
              <Field label="Clinical Impression" value={soap.clinicalImpression} onChange={set("clinicalImpression")} rows={3} />
            </div>

            {/* P – Plan */}
            <div className="bg-white rounded-2xl shadow-card p-6">
              <SectionHeader letter="P" theme={THEMES.P} title="Plan" subtitle="Treatment and management plan" />
              <Field label="Medications Prescribed" value={soap.medications} onChange={set("medications")} rows={4} accent theme={THEMES.P} />
              <Field label="Procedures & Tests Ordered" value={soap.procedures} onChange={set("procedures")} rows={3} />
              <Field label="Follow-up Instructions" value={soap.followUp} onChange={set("followUp")} rows={2} />
              <Field label="Patient Education" value={soap.patientEducation} onChange={set("patientEducation")} rows={2} />
              <Field label="Referrals" value={soap.referrals} onChange={set("referrals")} rows={2} />
            </div>

          </div>
        </div>

        {/* ── Footer ── */}
        <footer className="bg-white border-t border-slate-100 px-4 sm:px-6 py-4 flex-shrink-0">
          <div className="bg-white px-5 py-4 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5 min-w-0">
              <svg className="w-5 h-5 text-slate-400 flex-shrink-0 hidden sm:block" fill="none" stroke="currentColor" strokeWidth={1.6} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                <path d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 0 0-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 0 0 3.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 0 0 3.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 0 0-3.09 3.09z" />
                <path d="M18.259 8.715L18 9.75l-.259-1.035a3.375 3.375 0 0 0-2.455-2.456L14.25 6l1.036-.259a3.375 3.375 0 0 0 2.455-2.456L18 2.25l.259 1.035a3.375 3.375 0 0 0 2.456 2.456L21.75 6l-1.035.259a3.375 3.375 0 0 0-2.456 2.456z" />
              </svg>
              <span className="text-xs text-slate-500 truncate">This note was auto-generated by AI Scribe. Please review and edit as needed.</span>
            </div>
            <div className="flex items-center gap-2 flex-shrink-0">
              <button
                onClick={handleExportPdf}
                className="flex items-center gap-1.5 text-xs border border-slate-200 text-slate-600 px-3.5 py-2 rounded-lg hover:bg-slate-50 transition"
              >
                <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                  <polyline points="14 2 14 8 20 8" />
                  <line x1="9" y1="13" x2="15" y2="13" /><line x1="9" y1="17" x2="13" y2="17" />
                </svg>
                Export as PDF
              </button>
              <button
                onClick={() => navigate(`/continue-diagnosis?visit_id=${visitId}&patient_id=${patientId}&doctor_id=${doctorId}`)}
                className="flex items-center gap-1.5 text-xs text-white font-medium px-4 py-2 rounded-lg transition"
                style={{ background: "linear-gradient(135deg, #34d399, #059669)" }}
              >
                <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                  <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" /><polyline points="22 4 12 14.01 9 11.01" />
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
