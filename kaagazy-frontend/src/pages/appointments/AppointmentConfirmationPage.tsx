import React, { useState, useEffect, useRef } from "react";
import { useParams, useNavigate } from "react-router-dom";
import html2canvas from "html2canvas";
import jsPDF from "jspdf";
import { AppointmentAPI } from "../../services/appointment.service";
import type { Appointment, AppointmentReminder, AppointmentSlot } from "../../services/appointment.service";
import { DoctorAPI } from "../../services/doctor.service";
import type { DoctorListItem } from "../../services/doctor.service";
import { AppointmentStatusBadge } from "../../components/appointments/AppointmentStatusBadge";
import Sidebar from "../../components/Sidebar";

// ── Helpers ───────────────────────────────────────────────────────────────────
const fmtTime = (iso: string) =>
  new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

const fmtDate = (iso: string) =>
  new Date(iso).toLocaleDateString("en-IN", {
    weekday: "long", year: "numeric", month: "long", day: "numeric",
  });

// ── Reminder badge (screen) ───────────────────────────────────────────────────
type ReminderStatus = "sent" | "delivered" | "opened" | "pending" | "failed";

const REMINDER_CONFIG: Record<ReminderStatus, { label: string; cls: string; dot: string }> = {
  delivered: { label: "Delivered", cls: "bg-green-50 text-green-700 border-green-200", dot: "bg-green-500" },
  sent:      { label: "Sent",      cls: "bg-cyan-50 text-cyan-700 border-cyan-200",    dot: "bg-cyan-500" },
  opened:    { label: "Opened",    cls: "bg-blue-50 text-blue-700 border-blue-200",    dot: "bg-blue-500" },
  pending:   { label: "Pending",   cls: "bg-slate-50 text-slate-500 border-slate-200", dot: "bg-slate-400" },
  failed:    { label: "Failed",    cls: "bg-red-50 text-red-600 border-red-200",       dot: "bg-red-500" },
};

const STATUS_COLORS: Record<ReminderStatus, string> = {
  delivered: "#15803d", sent: "#0e7490", opened: "#1d4ed8",
  pending: "#94a3b8", failed: "#dc2626",
};

const ReminderBadge: React.FC<{ status: ReminderStatus }> = ({ status }) => {
  const cfg = REMINDER_CONFIG[status];
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full text-xs font-medium border px-2.5 py-1 ${cfg.cls}`}>
      <span className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${cfg.dot}`} />
      {cfg.label}
    </span>
  );
};

// ── Page ──────────────────────────────────────────────────────────────────────
const AppointmentConfirmationPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const printRef = useRef<HTMLDivElement>(null);

  const [appointment, setAppointment] = useState<Appointment | null>(null);
  const [slot, setSlot] = useState<AppointmentSlot | null>(null);
  const [doctors, setDoctors] = useState<DoctorListItem[]>([]);
  const [reminders, setReminders] = useState<AppointmentReminder[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    DoctorAPI.list({ is_active: true }).then(setDoctors).catch(() => {});
  }, []);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    Promise.all([
      AppointmentAPI.get(id),
      AppointmentAPI.getReminders(id).catch(() => [] as AppointmentReminder[]),
    ])
      .then(([appt, rems]) => {
        setAppointment(appt);
        setReminders(rems);
        AppointmentAPI.getSlot(appt.slot_id).then(setSlot).catch(() => {});
      })
      .catch(() => setError("Appointment not found."))
      .finally(() => setLoading(false));
  }, [id]);

  const doctorName = appointment
    ? doctors.find((d) => d.doctor_id === appointment.doctor_id)?.name
    : undefined;

  const handleDownload = async () => {
    if (!printRef.current || !appointment) return;
    setDownloading(true);
    try {
      // Make visible, capture, hide
      printRef.current.style.left = "0";
      printRef.current.style.top = "0";
      printRef.current.style.zIndex = "-1";
      await new Promise((r) => requestAnimationFrame(r));

      const canvas = await html2canvas(printRef.current, {
        scale: 2,
        useCORS: true,
        backgroundColor: "#ffffff",
        width: 794,
        windowWidth: 794,
      });

      printRef.current.style.left = "-9999px";
      printRef.current.style.zIndex = "";

      const imgData = canvas.toDataURL("image/png");
      const pdf = new jsPDF({ orientation: "portrait", unit: "mm", format: "a4" });
      const pageW = pdf.internal.pageSize.getWidth();
      const pageH = pdf.internal.pageSize.getHeight();
      const imgH = (canvas.height * pageW) / canvas.width;
      // If content is taller than A4, scale it down to fit
      const finalH = Math.min(imgH, pageH);
      const finalW = imgH > pageH ? (pageW * pageH) / imgH : pageW;
      const xOffset = (pageW - finalW) / 2;
      pdf.addImage(imgData, "PNG", xOffset, 0, finalW, finalH);
      pdf.save(`appointment-${appointment.appointment_id.slice(0, 8).toUpperCase()}.pdf`);
    } catch {
      if (printRef.current) {
        printRef.current.style.left = "-9999px";
        printRef.current.style.zIndex = "";
      }
    } finally {
      setDownloading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex h-screen bg-[#f7f8fc]">
        <Sidebar />
        <div className="flex-1 flex items-center justify-center lg:pl-[72px]">
          <div className="text-slate-400 text-sm animate-pulse">Loading confirmation…</div>
        </div>
      </div>
    );
  }

  if (error || !appointment) {
    return (
      <div className="flex h-screen bg-[#f7f8fc]">
        <Sidebar />
        <div className="flex-1 flex flex-col items-center justify-center gap-3 text-slate-400 lg:pl-[72px]">
          <p className="text-sm">{error || "Appointment not found."}</p>
          <button onClick={() => navigate("/appointments")} className="text-sm text-cyan-600 hover:underline">
            ← Back to Appointments
          </button>
        </div>
      </div>
    );
  }

  const isConfirmed = ["confirmed", "in_progress", "completed"].includes(appointment.status);
  const displayReminders = reminders.length > 0
    ? reminders.map((r) => ({
        channel: r.channel === "whatsapp" ? "WhatsApp" : r.channel === "sms" ? "SMS" : "Email",
        status: r.status as ReminderStatus,
      }))
    : [
        { channel: "SMS", status: "pending" as ReminderStatus },
        { channel: "WhatsApp", status: "pending" as ReminderStatus },
        { channel: "Email", status: "pending" as ReminderStatus },
      ];

  return (
    <div className="flex h-screen bg-[#f7f8fc] overflow-hidden">
      <Sidebar />

      <div className="flex-1 overflow-y-auto lg:pl-[72px] pt-14 lg:pt-0">
        {/* ── Banner ───────────────────────────────────────────────── */}
        <div className={`px-8 py-6 flex items-center gap-4 ${isConfirmed ? "bg-gradient-to-r from-green-500 to-emerald-500" : "bg-gradient-to-r from-cyan-500 to-blue-500"}`}>
          <div className="w-10 h-10 rounded-full bg-white/20 flex items-center justify-center flex-shrink-0">
            {isConfirmed ? (
              <svg className="w-5 h-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
              </svg>
            ) : (
              <svg className="w-5 h-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
              </svg>
            )}
          </div>
          <div>
            <h1 className="text-lg font-bold text-white leading-tight">
              {isConfirmed ? "Appointment Confirmed!" : "Appointment Booked"}
            </h1>
            <p className="text-white/80 text-sm mt-0.5">ID: {appointment.appointment_id.slice(0, 8).toUpperCase()}</p>
          </div>
          <div className="ml-auto"><AppointmentStatusBadge status={appointment.status} /></div>
        </div>

        {/* ── Cards ────────────────────────────────────────────────── */}
        <div className="p-6 grid grid-cols-1 lg:grid-cols-2 gap-5 max-w-4xl">
          <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-6 space-y-4">
            <h2 className="text-sm font-semibold text-slate-700 border-b border-slate-100 pb-2">Appointment Details</h2>
            <Row label="Doctor" value={doctorName ?? "—"} />
            <Row label="Date" value={slot ? fmtDate(slot.start_time) : fmtDate(appointment.created_at)} />
            {slot && (
              <Row label="Time" value={`${fmtTime(slot.start_time)} – ${fmtTime(slot.end_time)}`} />
            )}
            {appointment.arrived_at && <Row label="Arrived at" value={fmtTime(appointment.arrived_at)} />}
            {appointment.cancelled_at && <Row label="Cancelled at" value={fmtDate(appointment.cancelled_at)} />}
            {appointment.cancellation_reason && <Row label="Cancel reason" value={appointment.cancellation_reason} />}
            <Row label="Status"><AppointmentStatusBadge status={appointment.status} size="sm" /></Row>
            {appointment.notes && (
              <div className="pt-1">
                <p className="text-xs text-slate-400 mb-1">Notes</p>
                <p className="text-sm text-slate-700 bg-slate-50 rounded-xl px-3 py-2">{appointment.notes}</p>
              </div>
            )}
          </div>

          <div className="space-y-4">
            <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-6 space-y-4">
              <h2 className="text-sm font-semibold text-slate-700 border-b border-slate-100 pb-2">Reminders Sent</h2>
              <div className="space-y-3">
                {displayReminders.map(({ channel, status }) => (
                  <ReminderRow key={channel} channel={channel} status={status} />
                ))}
              </div>
            </div>
            <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-6">
              <h2 className="text-sm font-semibold text-slate-700 border-b border-slate-100 pb-2 mb-4">Next Steps</h2>
              <ul className="space-y-2.5">
                {[
                  "Patient will receive SMS and email reminders 24 hours before the appointment.",
                  "Receptionist should mark the patient as arrived when they check in.",
                  "Doctor can mark the appointment as complete after the consultation.",
                ].map((step, i) => (
                  <li key={i} className="flex items-start gap-2.5 text-xs text-slate-600">
                    <span className="w-4 h-4 rounded-full bg-cyan-100 text-cyan-600 font-semibold flex items-center justify-center flex-shrink-0 mt-0.5 text-[10px]">{i + 1}</span>
                    {step}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>

        {/* ── Footer ───────────────────────────────────────────────── */}
        <div className="px-6 pb-8 flex flex-wrap gap-3 max-w-4xl">
          <button onClick={() => navigate("/appointments")} className="px-5 py-2.5 rounded-xl border border-slate-200 text-sm text-slate-600 hover:bg-slate-50 transition font-medium">
            ← Back to Appointments
          </button>
          <button onClick={() => navigate("/appointments/calendar")} className="px-5 py-2.5 rounded-xl bg-cyan-500 text-white text-sm font-medium hover:bg-cyan-600 transition shadow-sm">
            View Calendar
          </button>
          <button onClick={handleDownload} disabled={downloading}
            className="flex items-center gap-2 px-5 py-2.5 rounded-xl border border-slate-200 text-sm text-slate-600 hover:bg-slate-50 transition font-medium disabled:opacity-60">
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
            </svg>
            {downloading ? "Saving…" : "Download PDF"}
          </button>
        </div>
      </div>

      {/* ── Hidden print template (captured by html2canvas) ──────── */}
      {appointment && (
        <div
          ref={printRef}
          style={{
            position: "fixed",
            left: "-9999px",
            top: "0",
            width: "794px",
            backgroundColor: "#ffffff",
            fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif',
            padding: "48px",
            boxSizing: "border-box",
          }}
        >
          {/* Header bar */}
          <div style={{
            background: isConfirmed ? "linear-gradient(to right, #22c55e, #10b981)" : "linear-gradient(to right, #06b6d4, #3b82f6)",
            borderRadius: "12px",
            padding: "24px 28px",
            marginBottom: "28px",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}>
            <div>
              <div style={{ color: "#ffffff", fontSize: "20px", fontWeight: "700", marginBottom: "4px" }}>
                {isConfirmed ? "Appointment Confirmed!" : "Appointment Booked"}
              </div>
              <div style={{ color: "rgba(255,255,255,0.85)", fontSize: "13px" }}>
                ID: {appointment.appointment_id.slice(0, 8).toUpperCase()}
              </div>
            </div>
            <div style={{
              backgroundColor: "rgba(255,255,255,0.25)",
              borderRadius: "20px",
              padding: "6px 14px",
              color: "#ffffff",
              fontSize: "12px",
              fontWeight: "600",
              textTransform: "capitalize",
            }}>
              {appointment.status.replace("_", " ")}
            </div>
          </div>

          {/* Two columns */}
          <div style={{ display: "flex", gap: "20px" }}>
            {/* Left: Appointment Details */}
            <div style={{
              flex: 1,
              border: "1px solid #e2e8f0",
              borderRadius: "12px",
              padding: "24px",
            }}>
              <div style={{ fontSize: "12px", fontWeight: "600", color: "#64748b", borderBottom: "1px solid #f1f5f9", paddingBottom: "10px", marginBottom: "16px", textTransform: "uppercase", letterSpacing: "0.05em" }}>
                Appointment Details
              </div>
              {[
                { label: "Doctor", value: doctorName ?? "—" },
                { label: "Date", value: slot ? fmtDate(slot.start_time) : fmtDate(appointment.created_at) },
                ...(slot ? [{ label: "Time", value: `${fmtTime(slot.start_time)} – ${fmtTime(slot.end_time)}` }] : []),
                ...(appointment.arrived_at ? [{ label: "Arrived at", value: fmtTime(appointment.arrived_at) }] : []),
                ...(appointment.cancelled_at ? [{ label: "Cancelled at", value: fmtDate(appointment.cancelled_at) }] : []),
                ...(appointment.cancellation_reason ? [{ label: "Cancel reason", value: appointment.cancellation_reason }] : []),
                { label: "Status", value: appointment.status.replace("_", " ") },
              ].map(({ label, value }) => (
                <div key={label} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "12px" }}>
                  <span style={{ fontSize: "12px", color: "#94a3b8" }}>{label}</span>
                  <span style={{ fontSize: "13px", fontWeight: "600", color: "#1e293b", textAlign: "right", maxWidth: "60%" }}>{value}</span>
                </div>
              ))}
              {appointment.notes && (
                <div style={{ marginTop: "12px", backgroundColor: "#f8fafc", borderRadius: "8px", padding: "10px 12px" }}>
                  <div style={{ fontSize: "11px", color: "#94a3b8", marginBottom: "4px" }}>Notes</div>
                  <div style={{ fontSize: "13px", color: "#334155" }}>{appointment.notes}</div>
                </div>
              )}
            </div>

            {/* Right: Reminders + Next Steps */}
            <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: "16px" }}>
              {/* Reminders */}
              <div style={{ border: "1px solid #e2e8f0", borderRadius: "12px", padding: "24px" }}>
                <div style={{ fontSize: "12px", fontWeight: "600", color: "#64748b", borderBottom: "1px solid #f1f5f9", paddingBottom: "10px", marginBottom: "16px", textTransform: "uppercase", letterSpacing: "0.05em" }}>
                  Reminders Sent
                </div>
                {displayReminders.map(({ channel, status }) => (
                  <div key={channel} style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "10px" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                      <div style={{
                        width: "28px", height: "28px", borderRadius: "8px", backgroundColor: "#f1f5f9",
                        display: "flex", alignItems: "center", justifyContent: "center",
                        fontSize: "11px", fontWeight: "700", color: "#64748b",
                      }}>
                        {channel[0]}
                      </div>
                      <span style={{ fontSize: "13px", color: "#334155" }}>{channel}</span>
                    </div>
                    <div style={{
                      display: "flex", alignItems: "center", gap: "5px",
                      border: "1px solid #e2e8f0", borderRadius: "20px",
                      padding: "4px 10px", fontSize: "11px", fontWeight: "600",
                      color: STATUS_COLORS[status],
                    }}>
                      <div style={{ width: "6px", height: "6px", borderRadius: "50%", backgroundColor: STATUS_COLORS[status] }} />
                      {REMINDER_CONFIG[status].label}
                    </div>
                  </div>
                ))}
              </div>

              {/* Next Steps */}
              <div style={{ border: "1px solid #e2e8f0", borderRadius: "12px", padding: "24px" }}>
                <div style={{ fontSize: "12px", fontWeight: "600", color: "#64748b", borderBottom: "1px solid #f1f5f9", paddingBottom: "10px", marginBottom: "16px", textTransform: "uppercase", letterSpacing: "0.05em" }}>
                  Next Steps
                </div>
                {[
                  "Patient will receive SMS and email reminders 24 hours before the appointment.",
                  "Receptionist should mark the patient as arrived when they check in.",
                  "Doctor can mark the appointment as complete after the consultation.",
                ].map((step, i) => (
                  <div key={i} style={{ display: "flex", gap: "10px", marginBottom: "10px" }}>
                    <div style={{
                      width: "18px", height: "18px", borderRadius: "50%", backgroundColor: "#e0f2fe",
                      color: "#0e7490", fontSize: "10px", fontWeight: "700", flexShrink: 0,
                      display: "flex", alignItems: "center", justifyContent: "center", marginTop: "1px",
                    }}>
                      {i + 1}
                    </div>
                    <span style={{ fontSize: "12px", color: "#475569", lineHeight: "1.5" }}>{step}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Footer */}
          <div style={{ marginTop: "28px", paddingTop: "16px", borderTop: "1px solid #f1f5f9", textAlign: "center", fontSize: "11px", color: "#94a3b8" }}>
            Generated on {new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" })}
          </div>
        </div>
      )}
    </div>
  );
};

// ── Sub-components ────────────────────────────────────────────────────────────
const Row: React.FC<{ label: string; value?: string; children?: React.ReactNode }> = ({ label, value, children }) => (
  <div className="flex items-center justify-between gap-4">
    <span className="text-xs text-slate-400 flex-shrink-0">{label}</span>
    {children ?? <span className="text-sm font-medium text-slate-800 text-right">{value}</span>}
  </div>
);

const ReminderRow: React.FC<{ channel: string; status: ReminderStatus }> = ({ channel, status }) => (
  <div className="flex items-center justify-between">
    <div className="flex items-center gap-2.5">
      <span className="w-7 h-7 rounded-lg bg-slate-100 flex items-center justify-center text-slate-500 text-xs font-bold">
        {channel[0]}
      </span>
      <span className="text-sm text-slate-700">{channel}</span>
    </div>
    <ReminderBadge status={status} />
  </div>
);

export default AppointmentConfirmationPage;
