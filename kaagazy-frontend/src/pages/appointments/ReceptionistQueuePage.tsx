import React, { useState, useEffect, useCallback, useMemo, useRef } from "react";
import { Link } from "react-router-dom";
import { toast } from "react-toastify";
import Sidebar from "../../components/Sidebar";
import { AppointmentAPI } from "../../services/appointment.service";
import type { AppointmentListItem, AppointmentSlot } from "../../services/appointment.service";
import { DoctorAPI } from "../../services/doctor.service";
import type { DoctorListItem } from "../../services/doctor.service";
import { PatientAPI } from "../../services/patient.service";
import type { PatientDbRecord } from "../../schemas/patient.schema";
import { AppointmentStatusBadge } from "../../components/appointments/AppointmentStatusBadge";
import { CancelAppointmentModal } from "../../components/appointments/CancelAppointmentModal";

// ── Helpers ───────────────────────────────────────────────────────────────────
const toDateStr = (d: Date) => d.toISOString().slice(0, 10);

const fmt = (iso?: string | null) => {
  if (!iso) return "—";
  return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
};

const fmtLong = (d: Date) =>
  d.toLocaleDateString("en-IN", { weekday: "long", year: "numeric", month: "long", day: "numeric" });

// ── Types ─────────────────────────────────────────────────────────────────────
type QueueItem = AppointmentListItem & {
  slot_start: string;
  slot_end: string;
  doctor_name: string;
  patient_name: string;
  patient_display_id?: string;
};

// Status config for queue rows
const ROW_BORDER: Record<string, string> = {
  scheduled:   "border-l-blue-400",
  confirmed:   "border-l-cyan-400",
  in_progress: "border-l-amber-400",
  completed:   "border-l-green-400",
  cancelled:   "border-l-slate-300",
  no_show:     "border-l-red-400",
};

// ── Queue Row ─────────────────────────────────────────────────────────────────
const QueueRow: React.FC<{
  item: QueueItem;
  queueNum: number;
  onRefresh: () => void;
}> = ({ item, queueNum, onRefresh }) => {
  const [busy, setBusy] = useState<string | null>(null);
  const [showCancel, setShowCancel] = useState(false);

  const act = async (label: string, fn: () => Promise<unknown>) => {
    setBusy(label);
    try {
      await fn();
      toast.success(`${label} successful`);
      onRefresh();
    } catch (e: any) {
      toast.error(e.message || `Failed: ${label}`);
    } finally {
      setBusy(null);
    }
  };

  const isActive = !["completed", "cancelled", "no_show"].includes(item.status);
  const borderCls = ROW_BORDER[item.status] ?? "border-l-slate-300";

  return (
    <>
      <div className={`bg-white rounded-2xl border border-slate-100 border-l-4 ${borderCls} shadow-sm px-4 py-3 flex items-center gap-4 hover:shadow-md transition-shadow`}>
        {/* Queue number */}
        <div className="w-8 h-8 rounded-full bg-slate-100 flex items-center justify-center flex-shrink-0">
          <span className="text-xs font-bold text-slate-500">{queueNum}</span>
        </div>

        {/* Time */}
        <div className="w-20 flex-shrink-0 text-center">
          <div className="text-sm font-bold text-slate-800">{fmt(item.slot_start)}</div>
          <div className="text-xs text-slate-400">{fmt(item.slot_end)}</div>
        </div>

        {/* Patient + Doctor */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-sm font-semibold text-slate-800 truncate">{item.patient_name}</span>
            {item.patient_display_id && (
              <span className="text-[11px] text-slate-400 font-mono">{item.patient_display_id}</span>
            )}
            <AppointmentStatusBadge status={item.status} size="sm" />
          </div>
          <div className="text-xs text-slate-400 mt-0.5 truncate">{item.doctor_name}</div>
          {item.arrived_at && (
            <div className="text-xs text-amber-600 mt-0.5 flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400 flex-shrink-0" />
              Arrived {fmt(item.arrived_at)}
            </div>
          )}
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2 flex-shrink-0 flex-wrap justify-end">
          {item.status === "scheduled" && (
            <button
              onClick={() => act("Confirmed", () => AppointmentAPI.confirm(item.appointment_id))}
              disabled={!!busy}
              className="px-3 py-1.5 rounded-lg text-xs font-medium bg-cyan-500 text-white hover:bg-cyan-600 disabled:opacity-40 transition"
            >
              {busy === "Confirmed" ? "…" : "Confirm"}
            </button>
          )}

          {item.status === "confirmed" && (
            <button
              onClick={() => act("Checked in", () => AppointmentAPI.checkin(item.appointment_id))}
              disabled={!!busy}
              className="px-3 py-1.5 rounded-lg text-xs font-medium bg-amber-500 text-white hover:bg-amber-600 disabled:opacity-40 transition"
            >
              {busy === "Checked in" ? "…" : "Check In"}
            </button>
          )}

          {item.status === "confirmed" && (
            <button
              onClick={() => act("No show", () => AppointmentAPI.noShow(item.appointment_id))}
              disabled={!!busy}
              className="px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-100 text-red-500 hover:bg-red-50 disabled:opacity-40 transition"
            >
              {busy === "No show" ? "…" : "No Show"}
            </button>
          )}

          {isActive && (
            <button
              onClick={() => setShowCancel(true)}
              disabled={!!busy}
              className="px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-100 text-slate-500 hover:bg-slate-200 disabled:opacity-40 transition"
            >
              Cancel
            </button>
          )}

          <Link
            to={`/appointments/confirmation/${item.appointment_id}`}
            className="px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-100 text-slate-500 hover:bg-slate-200 transition"
          >
            View
          </Link>
        </div>
      </div>

      <CancelAppointmentModal
        isOpen={showCancel}
        appointmentId={item.appointment_id}
        onClose={() => setShowCancel(false)}
        onSuccess={() => { setShowCancel(false); onRefresh(); }}
      />
    </>
  );
};

// ── Page ──────────────────────────────────────────────────────────────────────
const ReceptionistQueuePage: React.FC = () => {
  const today = toDateStr(new Date());

  const [appointments, setAppointments] = useState<AppointmentListItem[]>([]);
  const [slots, setSlots] = useState<AppointmentSlot[]>([]);
  const [doctors, setDoctors] = useState<DoctorListItem[]>([]);
  const [patients, setPatients] = useState<PatientDbRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [hideTerminal, setHideTerminal] = useState(false);
  const [lastRefreshed, setLastRefreshed] = useState(new Date());
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  const fetchAll = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    try {
      const isoDate = new Date(today).toISOString();
      const [appts, slotList] = await Promise.all([
        AppointmentAPI.list({ date: isoDate }),
        AppointmentAPI.listSlots({ date: isoDate }),
      ]);
      setAppointments(appts);
      setSlots(slotList);
      setLastRefreshed(new Date());
    } catch (e: any) {
      if (!silent) toast.error(e.message || "Failed to load queue");
    } finally {
      setLoading(false);
    }
  }, [today]);

  useEffect(() => {
    DoctorAPI.list({ is_active: true }).then(setDoctors).catch(() => {});
    PatientAPI.getAll().then(setPatients).catch(() => {});
  }, []);

  useEffect(() => {
    fetchAll();
    // Auto-refresh every 30 seconds
    intervalRef.current = setInterval(() => fetchAll(true), 30_000);
    return () => { if (intervalRef.current) clearInterval(intervalRef.current); };
  }, [fetchAll]);

  // Build lookup maps
  const slotMap = useMemo(() => {
    const m: Record<string, AppointmentSlot> = {};
    slots.forEach((s) => { m[s.slot_id] = s; });
    return m;
  }, [slots]);

  const doctorMap = useMemo(() => {
    const m: Record<string, string> = {};
    doctors.forEach((d) => { m[d.doctor_id] = d.name; });
    return m;
  }, [doctors]);

  const patientMap = useMemo(() => {
    const m: Record<string, { name: string; display_id?: string }> = {};
    patients.forEach((p) => {
      if (p.patient_id) {
        m[p.patient_id] = {
          name: p.name ?? `${p.first_name} ${p.last_name}`,
          display_id: p.display_id,
        };
      }
    });
    return m;
  }, [patients]);

  // Build enriched queue sorted by slot start time
  const queue: QueueItem[] = useMemo(() => {
    return appointments
      .map((a) => {
        const slot = slotMap[a.slot_id];
        if (!slot) return null;
        return {
          ...a,
          slot_start: slot.start_time,
          slot_end: slot.end_time,
          doctor_name: doctorMap[a.doctor_id] ?? "—",
          patient_name: patientMap[a.patient_id]?.name ?? "Unknown Patient",
          patient_display_id: patientMap[a.patient_id]?.display_id,
        };
      })
      .filter(Boolean)
      .sort((a, b) => new Date(a!.slot_start).getTime() - new Date(b!.slot_start).getTime()) as QueueItem[];
  }, [appointments, slotMap, doctorMap, patientMap]);

  const visibleQueue = useMemo(() => {
    if (!hideTerminal) return queue;
    return queue.filter((q) => !["completed", "cancelled", "no_show"].includes(q.status));
  }, [queue, hideTerminal]);

  // Stats
  const stats = useMemo(() => {
    const s = { waiting: 0, checked_in: 0, in_progress: 0, completed: 0, cancelled: 0, no_show: 0 };
    queue.forEach((q) => {
      if (q.status === "scheduled" || q.status === "confirmed") s.waiting++;
      if (q.status === "in_progress") s.in_progress++;
      if (q.status === "completed") s.completed++;
      if (q.status === "cancelled") s.cancelled++;
      if (q.status === "no_show") s.no_show++;
    });
    return s;
  }, [queue]);

  const activeCount = stats.waiting + stats.in_progress;

  return (
    <div className="flex h-screen bg-[#f7f8fc] overflow-hidden">
      <Sidebar />

      <div className="flex-1 overflow-y-auto min-w-0 lg:pl-[72px] pt-14 lg:pt-0">
        {/* ── Header ───────────────────────────────────────────────── */}
        <div className="px-6 pt-6 pb-4">
          <div className="flex items-start justify-between gap-4 flex-wrap">
            <div>
              <h1 className="text-xl font-bold text-slate-800">Receptionist Queue</h1>
              <p className="text-sm text-slate-400 mt-0.5">{fmtLong(new Date())}</p>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-xs text-slate-400">
                Updated {lastRefreshed.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })}
              </span>
              <button
                onClick={() => fetchAll()}
                className="flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 bg-white text-sm text-slate-600 hover:bg-slate-50 transition shadow-sm"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                </svg>
                Refresh
              </button>
            </div>
          </div>

          {/* Stats bar */}
          <div className="flex flex-wrap gap-2 mt-4">
            {[
              { label: "Waiting",     value: stats.waiting,     cls: "text-cyan-700 border-cyan-100 bg-cyan-50" },
              { label: "In Progress", value: stats.in_progress,  cls: "text-amber-700 border-amber-100 bg-amber-50" },
              { label: "Completed",   value: stats.completed,   cls: "text-green-700 border-green-100 bg-green-50" },
              { label: "No Show",     value: stats.no_show,     cls: "text-red-600 border-red-100 bg-red-50" },
              { label: "Cancelled",   value: stats.cancelled,   cls: "text-slate-600 border-slate-200 bg-slate-50" },
            ].map(({ label, value, cls }) => (
              <div key={label} className={`flex items-center gap-2 px-4 py-2 rounded-2xl border ${cls} shadow-sm`}>
                <span className="text-lg font-bold">{value}</span>
                <span className="text-xs font-medium opacity-80">{label}</span>
              </div>
            ))}
          </div>
        </div>

        {/* ── Toolbar ──────────────────────────────────────────────── */}
        <div className="px-6 pb-3 flex items-center justify-between gap-3">
          <p className="text-sm text-slate-500">
            {activeCount > 0
              ? `${activeCount} patient${activeCount !== 1 ? "s" : ""} still active`
              : "No active patients"}
          </p>
          <label className="flex items-center gap-2 text-sm text-slate-500 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={hideTerminal}
              onChange={(e) => setHideTerminal(e.target.checked)}
              className="rounded border-slate-300 text-cyan-500 focus:ring-cyan-400"
            />
            Hide completed / cancelled
          </label>
        </div>

        {/* ── Queue list ───────────────────────────────────────────── */}
        <div className="px-6 pb-8 space-y-2">
          {loading ? (
            <>
              {[1, 2, 3, 4].map((i) => (
                <div key={i} className="h-20 rounded-2xl bg-slate-100 animate-pulse" />
              ))}
            </>
          ) : visibleQueue.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-20 text-slate-400 gap-3">
              <svg className="w-12 h-12 opacity-25" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
              <p className="text-sm">
                {hideTerminal ? "No active patients in queue" : "No appointments for today"}
              </p>
            </div>
          ) : (
            visibleQueue.map((item, idx) => (
              <QueueRow
                key={item.appointment_id}
                item={item}
                queueNum={idx + 1}
                onRefresh={() => fetchAll(true)}
              />
            ))
          )}
        </div>
      </div>
    </div>
  );
};

export default ReceptionistQueuePage;
