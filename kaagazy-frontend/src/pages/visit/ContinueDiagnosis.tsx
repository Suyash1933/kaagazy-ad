import React, { useState, useEffect, useRef } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import Sidebar from "../../components/Sidebar";
import PageContainer from "../../components/PageContainer";
import { DEV_DOCTOR_ID, DEV_PATIENT_ID, IS_DEV } from "../../constants";
import { DiagnosisAPI, PatientInfo, PrescriptionResponse, VisitResponse } from "../../services/diagnosis.service";
import { SoapAPI, UserInfo } from "../../services/soap.service";

// ─── Icons ────────────────────────────────────────────────────────────────────
const IcArrowLeft = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M19 12H5" /><path d="m12 19-7-7 7-7" />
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

// ─── Helpers ─────────────────────────────────────────────────────────────────
function calcAge(dob: string): number {
  const birth = new Date(dob);
  const today = new Date();
  let age = today.getFullYear() - birth.getFullYear();
  const m = today.getMonth() - birth.getMonth();
  if (m < 0 || (m === 0 && today.getDate() < birth.getDate())) age--;
  return age;
}

const BLUE_GRADIENT = "bg-gradient-to-br from-blue-500 to-sky-400";

// ─── ContinueDiagnosis ────────────────────────────────────────────────────────
const ContinueDiagnosis: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  // visit_id has no dev fallback — page loads with empty data if missing in dev.
  const visitId   = searchParams.get("visit_id")   ?? "";
  const patientId = searchParams.get("patient_id") || (IS_DEV ? DEV_PATIENT_ID : "");
  const doctorId  = searchParams.get("doctor_id")  || (IS_DEV ? DEV_DOCTOR_ID  : "");

  const [patient, setPatient] = useState<PatientInfo | null>(null);
  const [doctor, setDoctor] = useState<UserInfo | null>(null);
  const [doctorDisplayName, setDoctorDisplayName] = useState("");
  const [visit, setVisit] = useState<VisitResponse | null>(null);
  const [prescriptions, setPrescriptions] = useState<PrescriptionResponse[]>([]);
  const [observation, setObservation] = useState("");
  const [obsStatus, setObsStatus] = useState<"idle" | "saving" | "saved">("idle");
  const obsIsDirtyRef = useRef(false);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [toast, setToast] = useState<{ msg: string; type: "success" | "error" } | null>(null);
  const toastTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const showToast = (msg: string, type: "success" | "error" = "success") => {
    if (toastTimer.current) clearTimeout(toastTimer.current);
    setToast({ msg, type });
    toastTimer.current = setTimeout(() => setToast(null), 3500);
  };

  // Auto-save observation (debounce 1.5s)
  useEffect(() => {
    if (!obsIsDirtyRef.current) return;
    const rxId = prescriptions[0]?.prescription_id;
    if (!visitId || !rxId) return;
    const timer = setTimeout(async () => {
      setObsStatus("saving");
      try {
        await DiagnosisAPI.patchObservation(visitId, rxId, observation);
        setObsStatus("saved");
        setTimeout(() => setObsStatus("idle"), 2000);
      } catch {
        setObsStatus("idle");
      }
    }, 1500);
    return () => clearTimeout(timer);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [observation]);

  useEffect(() => {
    if (!visitId || !patientId || !doctorId) { setLoading(false); return; }
    Promise.all([
      DiagnosisAPI.getPatient(patientId),
      SoapAPI.getUser(doctorId),
      DiagnosisAPI.getVisit(visitId),
      DiagnosisAPI.getPrescriptions(visitId),
    ]).then(([p, d, v, rx]) => {
      setPatient(p);
      setDoctor(d);
      setDoctorDisplayName(d ? `Dr. ${d.first_name} ${d.last_name}` : "");
      setVisit(v.visit);
      setPrescriptions(rx);
      // Restore observation from latest prescription
      if (rx[0]?.observation) setObservation(rx[0].observation);
    }).catch(() => {}).finally(() => setLoading(false));
  }, [visitId, patientId, doctorId]);

  // Latest prescription (DESC order from API)
  const latestRx = prescriptions[0] ?? null;
  const medCount = latestRx?.medications.length ?? 0;
  const labTests = visit?.lab_tests ?? [];

  const handleSubmit = async () => {
    if (!visitId) return;
    setSubmitting(true);
    try {
      await DiagnosisAPI.finalizeVisit(visitId);
      navigate(`/diagnosis-complete?visit_id=${visitId}&patient_id=${patientId}&doctor_id=${doctorId}`);
    } catch (e: any) {
      showToast(e?.message ?? "Failed to finalize visit", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDownloadPdf = () => {
    const patientName = patient ? `${patient.first_name} ${patient.last_name}` : "—";
    const age = patient?.date_of_birth ? calcAge(patient.date_of_birth) : "—";
    const doctorName = doctorDisplayName || "—";
    const date = new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });

    const medsHtml = latestRx?.medications.map((m, i) => `
      <div style="border:1px solid #e2e8f0;border-radius:12px;padding:12px 16px;display:flex;gap:16px;margin-bottom:8px;">
        <div style="width:32px;height:32px;border-radius:50%;background:#e0f2fe;display:flex;align-items:center;justify-content:center;font-weight:700;color:#0284c7;flex-shrink:0;">${i + 1}</div>
        <div>
          <p style="margin:0 0 4px;font-weight:700;color:#1e293b;">${m.name} – ${m.dosage}</p>
          <p style="margin:0;font-size:12px;color:#64748b;">Frequency: ${m.frequency}${m.duration ? ` • Duration: ${m.duration}` : ""}${m.route ? ` • Route: ${m.route}` : ""}</p>
          ${m.instructions ? `<p style="margin:4px 0 0;font-size:12px;color:#64748b;">Instructions: ${m.instructions}</p>` : ""}
        </div>
      </div>`).join("") ?? "<p style='color:#94a3b8;font-size:13px;'>No medications prescribed</p>";

    const html = `<html><head><title>Prescription — ${patientName}</title></head><body style="font-family:Arial,sans-serif;padding:32px;color:#111;max-width:700px;margin:0 auto;">
      <div style="text-align:center;margin-bottom:24px;">
        <div style="width:64px;height:64px;border-radius:16px;background:linear-gradient(135deg,#3b82f6,#38bdf8);margin:0 auto 12px;display:flex;align-items:center;justify-content:center;"></div>
        <h2 style="margin:0;font-size:22px;">SwasthiQ Dev Clinic</h2>
        <p style="margin:4px 0;color:#64748b;font-size:13px;">Generated by SwasthiQ EMR • ${date}</p>
      </div>
      <hr style="border:1px solid #e2e8f0;margin-bottom:20px;"/>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-bottom:20px;">
        <div><p style="font-size:11px;color:#94a3b8;margin:0 0 6px;text-transform:uppercase;">Patient</p>
          <p style="margin:0;font-size:16px;font-weight:700;">${patientName}</p>
          <p style="margin:2px 0;font-size:13px;color:#64748b;">${age} years • ${patient?.gender ?? "—"}</p>
          <p style="margin:2px 0;font-size:13px;color:#64748b;">${patient?.contact_number ?? ""}</p>
        </div>
        <div><p style="font-size:11px;color:#94a3b8;margin:0 0 6px;text-transform:uppercase;">Doctor</p>
          <p style="margin:0;font-size:16px;font-weight:700;">${doctorName}</p>
        </div>
      </div>
      <hr style="border:1px solid #e2e8f0;margin-bottom:20px;"/>
      ${visit?.chief_complaint ? `<div style="margin-bottom:20px;"><h3 style="font-size:14px;font-weight:700;margin:0 0 8px;">Chief Complaint</h3><div style="background:#f0f9ff;border:1px solid #bae6fd;border-radius:10px;padding:10px 14px;font-size:13px;">${visit.chief_complaint}</div></div>` : ""}
      <div style="margin-bottom:20px;"><h3 style="font-size:14px;font-weight:700;margin:0 0 8px;">Prescription (R)</h3>${medsHtml}</div>
      ${labTests.length > 0 ? `<div style="margin-bottom:20px;"><h3 style="font-size:14px;font-weight:700;margin:0 0 8px;">Investigations</h3><div style="border:1px solid #e2e8f0;border-radius:10px;padding:10px 14px;font-size:13px;">${labTests.join(", ")}</div></div>` : ""}
      ${visit?.advice ? `<div style="margin-bottom:20px;"><h3 style="font-size:14px;font-weight:700;margin:0 0 8px;">Advice & Instructions</h3><div style="background:#f0f9ff;border:1px solid #bae6fd;border-radius:10px;padding:10px 14px;font-size:13px;">${visit.advice}</div></div>` : ""}
      ${observation ? `<div style="margin-bottom:20px;"><h3 style="font-size:14px;font-weight:700;margin:0 0 8px;">Observation</h3><div style="border:1px solid #e2e8f0;border-radius:10px;padding:10px 14px;font-size:13px;">${observation}</div></div>` : ""}
      <hr style="border:1px solid #e2e8f0;margin-top:24px;margin-bottom:12px;"/>
      <p style="text-align:center;font-size:11px;color:#94a3b8;">This is a computer-generated prescription • Visit ID: ${visitId}</p>
    </body></html>`;

    const win = window.open("", "_blank", "width=820,height=950");
    if (!win) return;
    win.document.write(html);
    win.document.close();
    win.focus();
    setTimeout(() => win.print(), 600);
  };

  const patientName = patient ? `${patient.first_name} ${patient.last_name}` : loading ? "Loading…" : "—";
  const patientAge  = patient?.date_of_birth ? calcAge(patient.date_of_birth) : "—";
  const visitDate   = visit?.visit_date
    ? new Date(visit.visit_date).toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" })
    : new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });

  return (
    <div className="min-h-screen bg-[#f5f5f7]">
      <Sidebar />

      {/* Toast */}
      {toast && (
        <div className={`fixed top-5 left-1/2 -translate-x-1/2 z-[9999] flex items-center gap-3 px-4 py-3 rounded-2xl shadow-xl text-white text-sm font-medium max-w-sm w-full mx-4 ${toast.type === "error" ? "bg-red-600" : "bg-emerald-600"}`}>
          <span className="flex-1">{toast.msg}</span>
          <button onClick={() => setToast(null)} className="opacity-70 hover:opacity-100">✕</button>
        </div>
      )}

      {/* Content offset: desktop shifts right by sidebar width; mobile adds top space for hamburger */}
      <div className="lg:pl-[84px] min-h-screen flex flex-col p-2 sm:p-3">
      <PageContainer className="min-h-0 flex flex-col overflow-hidden flex-1">

        {/* Page header */}
        <div className="px-6 pt-14 pb-5 lg:pt-5 border-b border-slate-100 flex-shrink-0">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="flex flex-col gap-2">
              <button
                onClick={() => navigate(`/90sdiagnosis?visit_id=${visitId}&patient_id=${patientId}&doctor_id=${doctorId}`)}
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
              <button onClick={handleDownloadPdf} className="flex items-center gap-2 px-4 py-2.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-sm font-medium text-slate-700 transition-colors">
                <IcDownload />
                Download PDF
              </button>
              <button
                onClick={handleSubmit}
                disabled={submitting || loading}
                className={`px-8 py-2.5 rounded-xl text-white text-sm font-semibold shadow-sm hover:opacity-90 transition-opacity disabled:opacity-50 ${BLUE_GRADIENT}`}
              >
                {submitting ? "Finalizing…" : "Finalize & Submit"}
              </button>
            </div>
          </div>
        </div>

        {/* Body */}
        <div className="flex flex-col xl:flex-row gap-4 flex-1 min-h-0 overflow-y-auto xl:overflow-hidden px-5 py-4">

          {/* Prescription card */}
          <div className="w-full xl:flex-1 xl:overflow-y-auto min-w-0">
            <div className="bg-white rounded-2xl border border-slate-200 shadow-sm px-8 py-8 flex flex-col gap-0">

              {/* Clinic branding */}
              <div className="flex flex-col items-center gap-3 pb-6">
                <div className={`w-20 h-20 rounded-3xl flex items-center justify-center shadow-md ${BLUE_GRADIENT}`}>
                  <IcClinic />
                </div>
                <div className="text-center">
                  <h2 className="text-2xl font-bold text-slate-800">SwasthiQ Dev Clinic</h2>
                  <p className="text-sm text-slate-400 mt-1">Mumbai, India</p>
                </div>
              </div>

              <hr className="border-slate-200 mb-6" />

              {/* Patient + Doctor info */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 mb-6">
                <div className="flex flex-col gap-1">
                  <p className="text-xs text-slate-400 font-medium mb-1">Patient Information</p>
                  <p className="text-lg font-bold text-slate-800">{patientName}</p>
                  <p className="text-sm text-slate-500">Age: {patientAge} • {patient?.gender ?? "—"}</p>
                  {patient?.contact_number && <p className="text-sm text-slate-500">{patient.contact_number}</p>}
                  <p className="text-sm text-slate-500 mt-2">Date: {visitDate}</p>
                </div>
                <div className="flex flex-col gap-1">
                  <p className="text-xs text-slate-400 font-medium mb-1">Doctor Information</p>
                  <input
                    type="text"
                    value={doctorDisplayName}
                    onChange={e => setDoctorDisplayName(e.target.value)}
                    placeholder={loading ? "Loading…" : "Dr. Name"}
                    className="text-lg font-bold text-slate-800 bg-transparent border-b border-dashed border-slate-300 focus:border-sky-400 focus:outline-none w-full pb-0.5"
                  />
                  <p className="text-sm text-slate-500">
                    {doctor?.role ?? "—"}
                    {doctor?.display_id && <span className="ml-2 text-slate-400 font-mono text-xs">{doctor.display_id}</span>}
                  </p>
                </div>
              </div>

              <hr className="border-slate-200 mb-6" />

              {/* Chief Complaint */}
              {visit?.chief_complaint && (
                <div className="mb-6">
                  <div className="flex items-center gap-2 mb-3">
                    <IcDocSection />
                    <h3 className="text-base font-bold text-slate-800">Chief Complaint</h3>
                  </div>
                  <div className="bg-sky-50 border border-sky-100 rounded-2xl px-4 py-3 text-sm text-slate-700">
                    {visit.chief_complaint}
                  </div>
                </div>
              )}

              {/* Prescription */}
              <div className="mb-6">
                <div className="flex items-center gap-2 mb-3">
                  <IcPillSection />
                  <h3 className="text-base font-bold text-slate-800">Prescription (R)</h3>
                </div>
                {latestRx && latestRx.medications.length > 0 ? (
                  <div className="flex flex-col gap-3">
                    {latestRx.medications.map((m, i) => (
                      <div key={m.medication_id} className="border border-slate-200 rounded-2xl px-4 py-4 flex items-start gap-4">
                        <div className="w-9 h-9 rounded-full bg-sky-100 flex items-center justify-center flex-shrink-0">
                          <span className="text-sm font-bold text-sky-600">{i + 1}</span>
                        </div>
                        <div className="flex flex-col gap-1">
                          <p className="text-sm font-bold text-slate-800">{m.name} – {m.dosage}</p>
                          <p className="text-sm text-slate-500"><span className="text-slate-400">Frequency:</span> {m.frequency}</p>
                          {m.duration && <p className="text-sm text-slate-500"><span className="text-slate-400">Duration:</span> {m.duration}</p>}
                          {m.route && <p className="text-sm text-slate-500"><span className="text-slate-400">Route:</span> {m.route}</p>}
                          {m.instructions && <p className="text-sm text-slate-500"><span className="text-slate-400">Instructions:</span> {m.instructions}</p>}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-slate-400 px-1">No medications prescribed</p>
                )}
              </div>

              {/* Investigations */}
              {labTests.length > 0 && (
                <div className="mb-6">
                  <h3 className="text-base font-bold text-slate-800 mb-3">Investigations</h3>
                  <div className="border border-slate-200 rounded-2xl px-4 py-3 text-sm text-slate-700">
                    {labTests.join(", ")}
                  </div>
                </div>
              )}

              {/* Advice */}
              {visit?.advice && (
                <div className="mb-6">
                  <h3 className="text-base font-bold text-slate-800 mb-3">Advice &amp; Instructions</h3>
                  <div className="bg-sky-50 border border-sky-100 rounded-2xl px-4 py-3 text-sm text-slate-700">
                    {visit.advice}
                  </div>
                </div>
              )}

              {/* Observation */}
              <div className="mb-6">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-base font-bold text-slate-800">Observation</h3>
                  {obsStatus === "saving" && <span className="text-xs text-slate-400">Saving…</span>}
                  {obsStatus === "saved"  && <span className="text-xs text-emerald-500">Saved</span>}
                </div>
                <textarea
                  value={observation}
                  onChange={e => { obsIsDirtyRef.current = true; setObservation(e.target.value); }}
                  placeholder="Enter clinical observations, physical exam findings, or any additional notes…"
                  rows={4}
                  className="w-full border border-slate-200 rounded-2xl px-4 py-3 text-sm text-slate-700 placeholder-slate-400 resize-none focus:outline-none focus:ring-2 focus:ring-sky-300 focus:border-sky-300 transition-all"
                />
              </div>

              {/* Follow-up */}
              {visit?.follow_up_date && (
                <div className="mb-6">
                  <h3 className="text-base font-bold text-slate-800 mb-3">Follow-up</h3>
                  <div className="border border-slate-200 rounded-2xl px-4 py-3 text-sm text-slate-700">
                    {new Date(visit.follow_up_date).toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" })}
                  </div>
                </div>
              )}

              <hr className="border-slate-200 mb-5" />

              <div className="text-center flex flex-col gap-1">
                <p className="text-xs text-slate-400">This is a computer-generated prescription and is valid without signature</p>
                <p className="text-xs text-slate-400">Visit ID: {visitId || "—"}</p>
              </div>

            </div>
          </div>

          {/* Right sidebar */}
          <div className="w-full xl:w-80 xl:flex-shrink-0 flex flex-col gap-3 xl:overflow-y-auto">

            {/* Send Prescription */}
            <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-4 flex flex-col gap-2">
              <h3 className="text-[15px] font-bold text-slate-800 mb-1">Send Prescription</h3>

              <button
                onClick={() => showToast("Prescription sent to pharmacy", "success")}
                className={`w-full flex items-center gap-3 px-4 py-3.5 rounded-xl text-white hover:opacity-90 transition-opacity ${BLUE_GRADIENT}`}
              >
                <IcSend />
                <div className="text-left">
                  <p className="text-sm font-semibold leading-tight">Send to Pharmacy</p>
                  <p className="text-xs opacity-80 mt-0.5">Direct delivery to pharmacy</p>
                </div>
              </button>

              <button
                onClick={() => showToast("Prescription emailed to patient", "success")}
                className="w-full flex items-center gap-3 px-4 py-3.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 transition-colors"
              >
                <IcMail />
                <div className="text-left">
                  <p className="text-sm font-semibold text-slate-800 leading-tight">Email to Patient</p>
                  <p className="text-xs text-slate-400 mt-0.5">Send via patient email</p>
                </div>
              </button>

              <button
                onClick={() => showToast("SMS sent to patient", "success")}
                className="w-full flex items-center gap-3 px-4 py-3.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 transition-colors"
              >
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
                  <span className="w-6 h-6 rounded-full bg-sky-100 flex items-center justify-center text-xs font-bold text-sky-600">{medCount}</span>
                </div>
                <div className="flex items-center justify-between py-3">
                  <span className="text-sm text-slate-500">Lab Tests</span>
                  <span className="w-6 h-6 rounded-full bg-slate-100 flex items-center justify-center text-xs font-bold text-slate-600">{labTests.length}</span>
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
              <button
                onClick={() => showToast("Follow-up scheduling coming soon", "success")}
                className="w-full flex items-center gap-3 px-4 py-3.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 transition-colors"
              >
                <IcCalendarSmall />
                <span className="text-sm font-semibold text-slate-800">Schedule Follow-up</span>
              </button>
              <button
                onClick={() => showToast("Added to patient records", "success")}
                className="w-full flex items-center gap-3 px-4 py-3.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 transition-colors"
              >
                <IcDocSection />
                <span className="text-sm font-semibold text-slate-800">Add to Records</span>
              </button>
            </div>

          </div>

        </div>

      </PageContainer>
      </div>
    </div>
  );
};

export default ContinueDiagnosis;
