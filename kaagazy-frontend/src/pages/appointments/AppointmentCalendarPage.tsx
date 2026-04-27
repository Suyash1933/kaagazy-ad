import React, { useState, useEffect, useMemo, useCallback } from "react";
import { toast } from "react-toastify";
import Sidebar from "../../components/Sidebar";
import { AppointmentAPI } from "../../services/appointment.service";
import type { AppointmentListItem, AppointmentSlot } from "../../services/appointment.service";
import { DoctorAPI } from "../../services/doctor.service";
import type { DoctorListItem } from "../../services/doctor.service";
import { BookAppointmentModal } from "../../components/appointments/BookAppointmentModal";
import { AppointmentStatusBadge } from "../../components/appointments/AppointmentStatusBadge";

// ── Constants ─────────────────────────────────────────────────────────────────
const HOUR_PX = 64;
const DAY_START = 7;
const DAY_END = 21;
const HOURS = Array.from({ length: DAY_END - DAY_START }, (_, i) => DAY_START + i);
const DAY_LABELS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const MONTH_LABELS = ["January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December"];

const DOCTOR_PALETTE: { hex: string; light: string }[] = [
  { hex: "#3b82f6", light: "#bfdbfe" },
  { hex: "#f97316", light: "#fed7aa" },
  { hex: "#8b5cf6", light: "#ddd6fe" },
  { hex: "#10b981", light: "#a7f3d0" },
  { hex: "#ef4444", light: "#fecaca" },
  { hex: "#06b6d4", light: "#a5f3fc" },
  { hex: "#f59e0b", light: "#fde68a" },
  { hex: "#ec4899", light: "#fbcfe8" },
];

// ── Helpers ───────────────────────────────────────────────────────────────────
const toDateStr = (d: Date) => {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
};

const fmtTime = (iso: string) =>
  new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

const fmtLongDate = (dateStr: string) =>
  new Date(dateStr + "T00:00:00").toLocaleDateString("en-IN", {
    weekday: "long",
    year: "numeric",
    month: "long",
    day: "numeric",
  });

const getWeekDates = (dateStr: string): string[] => {
  const d = new Date(dateStr + "T00:00:00");
  const dow = d.getDay(); // 0=Sun
  const monday = new Date(d);
  monday.setDate(d.getDate() - (dow === 0 ? 6 : dow - 1));
  return Array.from({ length: 7 }, (_, i) => {
    const day = new Date(monday);
    day.setDate(monday.getDate() + i);
    return toDateStr(day);
  });
};

// ── Status dot ────────────────────────────────────────────────────────────────
const STATUS_DOT: Record<string, string> = {
  scheduled:   "bg-blue-500",
  confirmed:   "bg-cyan-500",
  in_progress: "bg-amber-500",
  completed:   "bg-green-500",
  cancelled:   "bg-slate-400",
  no_show:     "bg-red-400",
};
const STATUS_LABEL: Record<string, string> = {
  scheduled:   "Scheduled",
  confirmed:   "Confirmed",
  in_progress: "In Progress",
  completed:   "Completed",
  cancelled:   "Cancelled",
  no_show:     "No Show",
};
const StatusDot: React.FC<{ status: string }> = ({ status }) => (
  <span className={`inline-flex items-center gap-1 text-[9px] font-medium text-white rounded-full px-1.5 py-0.5 flex-shrink-0 ${STATUS_DOT[status] ?? "bg-slate-400"}`}>
    {STATUS_LABEL[status] ?? status}
  </span>
);

// ── Types ─────────────────────────────────────────────────────────────────────
type ViewMode = "day" | "week" | "month";

type EnrichedAppt = AppointmentListItem & {
  start_time: string;
  end_time: string;
  doctor_name?: string;
  colorIdx: number;
};

// ── Page ──────────────────────────────────────────────────────────────────────
const AppointmentCalendarPage: React.FC = () => {
  const [viewMode, setViewMode] = useState<ViewMode>("day");
  const [selectedDate, setSelectedDate] = useState(toDateStr(new Date()));
  const [appointments, setAppointments] = useState<AppointmentListItem[]>([]);
  const [slots, setSlots] = useState<AppointmentSlot[]>([]);
  const [doctors, setDoctors] = useState<DoctorListItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [isBookOpen, setIsBookOpen] = useState(false);
  const [hoveredAppt, setHoveredAppt] = useState<EnrichedAppt | null>(null);
  const [showRightPanel, setShowRightPanel] = useState(false);
  const [filterDoctorId, setFilterDoctorId] = useState<string | null>(null);

  // 6-month navigation range
  const today = useMemo(() => toDateStr(new Date()), []);
  const minDate = useMemo(() => {
    const d = new Date(); d.setMonth(d.getMonth() - 6); return toDateStr(d);
  }, []);
  const maxDate = useMemo(() => {
    const d = new Date(); d.setMonth(d.getMonth() + 6); return toDateStr(d);
  }, []);

  const weekDates = useMemo(() => getWeekDates(selectedDate), [selectedDate]);

  useEffect(() => {
    DoctorAPI.list({ is_active: true }).then(setDoctors).catch(() => {});
  }, []);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      let appts: AppointmentListItem[];
      let slotList: AppointmentSlot[];

      // Use plain date strings ("YYYY-MM-DD") which JS parses as UTC midnight —
      // avoids the local-midnight-to-UTC shift that loses a day in IST (+05:30).
      if (viewMode === "day") {
        const isoDate = new Date(selectedDate).toISOString();
        [appts, slotList] = await Promise.all([
          AppointmentAPI.list({ date: isoDate }),
          AppointmentAPI.listSlots({ date: isoDate }),
        ]);
      } else if (viewMode === "week") {
        const startIso = new Date(weekDates[0]).toISOString();
        const endIso = new Date(weekDates[6] + "T23:59:59Z").toISOString();
        [appts, slotList] = await Promise.all([
          AppointmentAPI.list({ start_date: startIso, end_date: endIso }),
          AppointmentAPI.listSlots({ start_date: startIso, end_date: endIso }),
        ]);
      } else {
        const [year, month] = selectedDate.split("-").map(Number);
        const startIso = new Date(`${year}-${String(month).padStart(2, "0")}-01`).toISOString();
        const endIso = new Date(`${year}-${String(month + 1 > 12 ? 1 : month + 1).padStart(2, "0")}-01`).toISOString();
        [appts, slotList] = await Promise.all([
          AppointmentAPI.list({ start_date: startIso, end_date: endIso }),
          AppointmentAPI.listSlots({ start_date: startIso, end_date: endIso }),
        ]);
      }
      setAppointments(appts);
      setSlots(slotList);
    } catch (e: any) {
      toast.error(e.message || "Failed to load appointments");
    } finally {
      setLoading(false);
    }
  }, [selectedDate, viewMode, weekDates]);

  useEffect(() => { fetchData(); }, [fetchData]);

  // Lookups
  const doctorColorMap = useMemo(() => {
    const m: Record<string, number> = {};
    doctors.forEach((d, i) => { m[d.doctor_id] = i % DOCTOR_PALETTE.length; });
    return m;
  }, [doctors]);

  const doctorNameMap = useMemo(() => {
    const m: Record<string, string> = {};
    doctors.forEach((d) => { m[d.doctor_id] = d.name; });
    return m;
  }, [doctors]);

  const slotMap = useMemo(() => {
    const m: Record<string, AppointmentSlot> = {};
    slots.forEach((s) => { m[s.slot_id] = s; });
    return m;
  }, [slots]);

  const enriched: EnrichedAppt[] = useMemo(() => {
    return appointments
      .map((a) => {
        const slot = slotMap[a.slot_id];
        if (!slot) return null;
        return {
          ...a,
          start_time: slot.start_time,
          end_time: slot.end_time,
          doctor_name: doctorNameMap[a.doctor_id],
          colorIdx: doctorColorMap[a.doctor_id] ?? 0,
        };
      })
      .filter(Boolean) as EnrichedAppt[];
  }, [appointments, slotMap, doctorNameMap, doctorColorMap]);

  const stats = useMemo(() => {
    const s = { total: appointments.length, scheduled: 0, confirmed: 0, in_progress: 0, completed: 0, cancelled: 0, no_show: 0 };
    appointments.forEach((a) => { (s as any)[a.status] = ((s as any)[a.status] ?? 0) + 1; });
    return s;
  }, [appointments]);

  const doctorStats = useMemo(() => {
    const m: Record<string, number> = {};
    appointments.forEach((a) => { m[a.doctor_id] = (m[a.doctor_id] ?? 0) + 1; });
    return Object.entries(m).map(([id, count]) => ({
      id, name: doctorNameMap[id] ?? id.slice(0, 8), count, colorIdx: doctorColorMap[id] ?? 0,
    }));
  }, [appointments, doctorNameMap, doctorColorMap]);

  const filteredEnriched = useMemo(
    () => filterDoctorId ? enriched.filter((a) => a.doctor_id === filterDoctorId) : enriched,
    [enriched, filterDoctorId]
  );

  // Group enriched appointments by date string for week/month views
  const apptsByDate = useMemo(() => {
    const m: Record<string, EnrichedAppt[]> = {};
    filteredEnriched.forEach((a) => {
      const d = toDateStr(new Date(a.start_time));
      if (!m[d]) m[d] = [];
      m[d].push(a);
    });
    return m;
  }, [filteredEnriched]);

  const apptCountByDate = useMemo(() => {
    const m: Record<string, number> = {};
    filteredEnriched.forEach((a) => {
      const d = toDateStr(new Date(a.start_time));
      m[d] = (m[d] ?? 0) + 1;
    });
    return m;
  }, [filteredEnriched]);

  const getBlockStyle = (appt: EnrichedAppt): React.CSSProperties => {
    const start = new Date(appt.start_time);
    const end = new Date(appt.end_time);
    const startH = start.getHours() + start.getMinutes() / 60;
    const endH = end.getHours() + end.getMinutes() / 60;
    const top = (startH - DAY_START) * HOUR_PX;
    const height = Math.max((endH - startH) * HOUR_PX, 44);
    const color = DOCTOR_PALETTE[appt.colorIdx];
    return {
      top: `${top}px`,
      height: `${height}px`,
      backgroundColor: color.light,
      borderLeft: `3px solid ${color.hex}`,
      boxShadow: "0 1px 3px rgba(0,0,0,0.08)",
    };
  };

  const navigate = (direction: number) => {
    const d = new Date(selectedDate + "T00:00:00");
    if (viewMode === "day") d.setDate(d.getDate() + direction);
    else if (viewMode === "week") d.setDate(d.getDate() + 7 * direction);
    else d.setMonth(d.getMonth() + direction);
    const newDate = toDateStr(d);
    if (newDate < minDate || newDate > maxDate) return;
    setSelectedDate(newDate);
  };

  const isToday = (dateStr: string) => dateStr === today;

  const headerLabel = () => {
    if (viewMode === "day") {
      return isToday(selectedDate) ? "Today" : fmtLongDate(selectedDate).split(",")[0];
    }
    if (viewMode === "week") {
      const [y, m, d] = weekDates[0].split("-").map(Number);
      const [, , d2] = weekDates[6].split("-").map(Number);
      const [, m2, ] = weekDates[6].split("-").map(Number);
      if (m === m2) return `${MONTH_LABELS[m - 1]} ${d}–${d2}, ${y}`;
      return `${MONTH_LABELS[m - 1]} ${d} – ${MONTH_LABELS[m2 - 1]} ${d2}`;
    }
    const [y, m] = selectedDate.split("-").map(Number);
    return `${MONTH_LABELS[m - 1]} ${y}`;
  };

  // ── Day view ──────────────────────────────────────────────────────────────
  const renderDayView = () => (
    <div className="flex-1 overflow-y-auto relative">
      <div className="flex min-h-full">
        <div className="w-14 flex-shrink-0 bg-white border-r border-slate-100 sticky left-0 z-10">
          {HOURS.map((h) => (
            <div key={h} className="border-b border-slate-100 flex items-start justify-end pr-2 pt-1" style={{ height: HOUR_PX }}>
              <span className="text-[11px] text-slate-400 -translate-y-2">
                {h === 12 ? "12 PM" : h > 12 ? `${h - 12} PM` : `${h} AM`}
              </span>
            </div>
          ))}
        </div>
        <div className="flex-1 relative" style={{ height: HOURS.length * HOUR_PX }}>
          {HOURS.map((h) => (
            <div key={h} className="absolute left-0 right-0 border-b border-slate-100" style={{ top: (h - DAY_START) * HOUR_PX, height: HOUR_PX }} />
          ))}
          {HOURS.map((h) => (
            <div key={`half-${h}`} className="absolute left-0 right-0 border-b border-dashed border-slate-50" style={{ top: (h - DAY_START) * HOUR_PX + HOUR_PX / 2 }} />
          ))}
          {isToday(selectedDate) && (() => {
            const now = new Date();
            const nowH = now.getHours() + now.getMinutes() / 60;
            if (nowH < DAY_START || nowH > DAY_END) return null;
            return (
              <div className="absolute left-0 right-0 z-20 flex items-center pointer-events-none" style={{ top: (nowH - DAY_START) * HOUR_PX }}>
                <div className="w-2.5 h-2.5 rounded-full bg-cyan-500 -ml-1.5 flex-shrink-0" />
                <div className="flex-1 h-[2px] bg-cyan-400 opacity-80" />
              </div>
            );
          })()}
          {loading && (
            <div className="absolute inset-0 flex items-center justify-center bg-white/60">
              <div className="text-sm text-slate-400 animate-pulse">Loading…</div>
            </div>
          )}
          {!loading && filteredEnriched.length === 0 && (
            <div className="absolute inset-0 flex flex-col items-center justify-center text-slate-400 gap-2">
              <svg className="w-10 h-10 opacity-30" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
              </svg>
              <p className="text-sm">{filterDoctorId ? "No appointments for this doctor" : "No appointments scheduled"}</p>
              {!filterDoctorId && <button onClick={() => setIsBookOpen(true)} className="text-xs text-cyan-600 hover:underline">+ Book one now</button>}
            </div>
          )}
          {filteredEnriched.map((appt) => {
            const color = DOCTOR_PALETTE[appt.colorIdx];
            return (
              <div
                key={appt.appointment_id}
                className="absolute left-2 right-3 rounded-lg px-2.5 py-1.5 cursor-pointer hover:brightness-95 transition-all z-10 overflow-hidden"
                style={getBlockStyle(appt)}
                onMouseEnter={() => setHoveredAppt(appt)}
                onMouseLeave={() => setHoveredAppt(null)}
              >
                <div className="flex items-center justify-between gap-1 mb-0.5">
                  <div className="text-[11px] font-semibold truncate" style={{ color: color.hex }}>{appt.doctor_name ?? "Doctor"}</div>
                  <StatusDot status={appt.status} />
                </div>
                <div className="text-[11px] text-slate-600 truncate">{fmtTime(appt.start_time)} – {fmtTime(appt.end_time)}</div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );

  // ── Week view ─────────────────────────────────────────────────────────────
  const renderWeekView = () => (
    <div className="flex-1 overflow-auto">
      <div className="flex min-w-[640px]">
        {/* Time labels */}
        <div className="w-14 flex-shrink-0 bg-white border-r border-slate-100 sticky left-0 z-20">
          <div className="h-10 border-b border-slate-100" />
          {HOURS.map((h) => (
            <div key={h} className="border-b border-slate-100 flex items-start justify-end pr-2 pt-1" style={{ height: HOUR_PX }}>
              <span className="text-[11px] text-slate-400 -translate-y-2">
                {h === 12 ? "12 PM" : h > 12 ? `${h - 12} PM` : `${h} AM`}
              </span>
            </div>
          ))}
        </div>

        {/* Day columns */}
        <div className="flex flex-1">
          {weekDates.map((dateStr, colIdx) => {
            const date = new Date(dateStr + "T00:00:00");
            const dayLabel = DAY_LABELS[date.getDay()];
            const dayNum = date.getDate();
            const isSelected = dateStr === selectedDate;
            const isTodayCol = isToday(dateStr);
            const dayAppts = apptsByDate[dateStr] ?? [];

            return (
              <div key={dateStr} className={`flex-1 flex flex-col border-r border-slate-100 ${colIdx === 6 ? "border-r-0" : ""}`}>
                {/* Column header */}
                <div
                  className={`h-10 flex flex-col items-center justify-center border-b border-slate-100 cursor-pointer ${isSelected ? "bg-cyan-50" : "bg-white hover:bg-slate-50"}`}
                  onClick={() => { setSelectedDate(dateStr); setViewMode("day"); }}
                >
                  <span className="text-[10px] text-slate-400 font-medium">{dayLabel}</span>
                  <span className={`text-sm font-bold ${isTodayCol ? "text-cyan-600" : "text-slate-700"}`}>{dayNum}</span>
                </div>

                {/* Time grid */}
                <div className="relative flex-1" style={{ height: HOURS.length * HOUR_PX }}>
                  {HOURS.map((h) => (
                    <div key={h} className="absolute left-0 right-0 border-b border-slate-100" style={{ top: (h - DAY_START) * HOUR_PX, height: HOUR_PX }} />
                  ))}

                  {/* Current time line */}
                  {isTodayCol && (() => {
                    const now = new Date();
                    const nowH = now.getHours() + now.getMinutes() / 60;
                    if (nowH < DAY_START || nowH > DAY_END) return null;
                    return (
                      <div className="absolute left-0 right-0 z-20 flex items-center pointer-events-none" style={{ top: (nowH - DAY_START) * HOUR_PX }}>
                        <div className="flex-1 h-[2px] bg-cyan-400 opacity-80" />
                      </div>
                    );
                  })()}

                  {dayAppts.map((appt) => {
                    const color = DOCTOR_PALETTE[appt.colorIdx];
                    return (
                      <div
                        key={appt.appointment_id}
                        className="absolute left-1 right-1 rounded px-1.5 py-1 cursor-pointer hover:brightness-95 transition-all z-10 overflow-hidden"
                        style={getBlockStyle(appt)}
                        onMouseEnter={() => setHoveredAppt(appt)}
                        onMouseLeave={() => setHoveredAppt(null)}
                      >
                        <div className="text-[10px] font-semibold truncate" style={{ color: color.hex }}>{appt.doctor_name ?? "Dr."}</div>
                        <div className="text-[9px] text-slate-500 truncate">{fmtTime(appt.start_time)}</div>
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );

  // ── Month view ────────────────────────────────────────────────────────────
  const renderMonthView = () => {
    const [year, month] = selectedDate.split("-").map(Number);
    const firstDay = new Date(year, month - 1, 1);
    const daysInMonth = new Date(year, month, 0).getDate();
    const startDow = firstDay.getDay(); // 0=Sun

    const cells: (string | null)[] = [];
    for (let i = 0; i < startDow; i++) cells.push(null);
    for (let d = 1; d <= daysInMonth; d++) {
      cells.push(`${year}-${String(month).padStart(2, "0")}-${String(d).padStart(2, "0")}`);
    }
    while (cells.length % 7 !== 0) cells.push(null);

    const rows: (string | null)[][] = [];
    for (let i = 0; i < cells.length; i += 7) rows.push(cells.slice(i, i + 7));

    return (
      <div className="flex-1 overflow-auto p-4">
        <div className="grid grid-cols-7 gap-px bg-slate-100 rounded-xl overflow-hidden border border-slate-100">
          {/* Day headers */}
          {DAY_LABELS.map((d) => (
            <div key={d} className="bg-white text-center py-2 text-[11px] font-semibold text-slate-400">{d}</div>
          ))}

          {/* Day cells */}
          {cells.map((dateStr, idx) => {
            if (!dateStr) {
              return <div key={`empty-${idx}`} className="bg-white min-h-[80px]" />;
            }
            const count = apptCountByDate[dateStr] ?? 0;
            const isTodayCell = isToday(dateStr);
            const isSelected = dateStr === selectedDate;
            const dayNum = parseInt(dateStr.split("-")[2], 10);
            const dayAppts = (apptsByDate[dateStr] ?? []).slice(0, 3);

            return (
              <div
                key={dateStr}
                className={`bg-white min-h-[80px] p-2 cursor-pointer transition-colors hover:bg-slate-50 ${isSelected ? "ring-2 ring-inset ring-cyan-400" : ""}`}
                onClick={() => { setSelectedDate(dateStr); setViewMode("day"); }}
              >
                <div className="flex items-center justify-between mb-1">
                  <span className={`text-sm font-bold w-6 h-6 flex items-center justify-center rounded-full ${isTodayCell ? "bg-cyan-500 text-white" : "text-slate-700"}`}>
                    {dayNum}
                  </span>
                  {count > 0 && (
                    <span className="text-[10px] bg-slate-100 text-slate-500 rounded-full px-1.5 py-0.5 font-medium">{count}</span>
                  )}
                </div>
                <div className="space-y-0.5">
                  {dayAppts.map((a) => (
                    <div
                      key={a.appointment_id}
                      className="text-[10px] truncate rounded px-1 py-0.5 font-medium"
                      style={{ backgroundColor: DOCTOR_PALETTE[a.colorIdx].light, color: DOCTOR_PALETTE[a.colorIdx].hex }}
                    >
                      {fmtTime(a.start_time)} {a.doctor_name?.split(" ").pop() ?? "Dr."}
                    </div>
                  ))}
                  {count > 3 && (
                    <div className="text-[10px] text-slate-400">+{count - 3} more</div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    );
  };

  // ── Right panel ───────────────────────────────────────────────────────────
  const renderRightPanel = () => (
    <div className="w-72 flex-shrink-0 bg-white border-l border-slate-100 overflow-y-auto">
      <div className="p-5 space-y-6">
        <div>
          <h3 className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider mb-3">
            {viewMode === "day" ? (isToday(selectedDate) ? "Today's" : "Day's") : viewMode === "week" ? "Week's" : "Month's"} Stats
          </h3>
          <div className="grid grid-cols-2 gap-2">
            {[
              { label: "Total", value: stats.total, cls: "text-slate-800" },
              { label: "Confirmed", value: stats.confirmed, cls: "text-cyan-600" },
              { label: "In Progress", value: stats.in_progress, cls: "text-amber-600" },
              { label: "Completed", value: stats.completed, cls: "text-green-600" },
              { label: "Scheduled", value: stats.scheduled, cls: "text-blue-600" },
              { label: "No Show", value: stats.no_show, cls: "text-red-500" },
            ].map(({ label, value, cls }) => (
              <div key={label} className="bg-slate-50 rounded-xl px-3 py-2.5">
                <div className={`text-xl font-bold ${cls}`}>{value}</div>
                <div className="text-[11px] text-slate-400 mt-0.5">{label}</div>
              </div>
            ))}
          </div>
        </div>

        {doctorStats.length > 0 && (
          <div>
            <h3 className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider mb-3">Active Doctors</h3>
            <div className="space-y-2">
              {doctorStats.map(({ id, name, count, colorIdx }) => (
                <div key={id} className="flex items-center gap-2.5">
                  <span className="w-3 h-3 rounded-sm flex-shrink-0" style={{ backgroundColor: DOCTOR_PALETTE[colorIdx].hex }} />
                  <span className="text-sm text-slate-700 flex-1 truncate">{name}</span>
                  <span className="text-xs font-medium text-slate-500 bg-slate-100 rounded-full px-2 py-0.5">{count}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {doctors.length > 0 && (
          <div>
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Doctors</h3>
              {filterDoctorId && (
                <button onClick={() => setFilterDoctorId(null)} className="text-[10px] text-cyan-600 hover:underline">
                  Clear filter
                </button>
              )}
            </div>
            <div className="space-y-1">
              {doctors.slice(0, 8).map((d) => {
                const colorIdx = doctorColorMap[d.doctor_id] ?? 0;
                const isActive = filterDoctorId === d.doctor_id;
                return (
                  <button
                    key={d.doctor_id}
                    onClick={() => setFilterDoctorId(isActive ? null : d.doctor_id)}
                    className={`w-full flex items-center gap-2.5 px-2 py-1.5 rounded-lg text-left transition ${
                      isActive ? "bg-cyan-50 ring-1 ring-cyan-200" : "hover:bg-slate-50"
                    }`}
                  >
                    <span className="w-3 h-3 rounded-sm flex-shrink-0" style={{ backgroundColor: DOCTOR_PALETTE[colorIdx].hex }} />
                    <span className={`text-xs flex-1 truncate ${isActive ? "text-cyan-700 font-medium" : "text-slate-600"}`}>{d.name}</span>
                    <span className="text-[10px] text-slate-400">{d.specialization}</span>
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {hoveredAppt && (
          <div className="bg-slate-50 rounded-2xl p-4 border border-slate-100 space-y-2">
            <h3 className="text-xs font-semibold text-slate-700 mb-2">Appointment</h3>
            <div className="flex justify-between text-xs">
              <span className="text-slate-400">Doctor</span>
              <span className="font-medium text-slate-700">{hoveredAppt.doctor_name ?? "—"}</span>
            </div>
            <div className="flex justify-between text-xs">
              <span className="text-slate-400">Time</span>
              <span className="font-medium text-slate-700">{fmtTime(hoveredAppt.start_time)} – {fmtTime(hoveredAppt.end_time)}</span>
            </div>
            <div className="flex justify-between text-xs items-center">
              <span className="text-slate-400">Status</span>
              <AppointmentStatusBadge status={hoveredAppt.status} size="sm" />
            </div>
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div className="flex h-screen bg-[#f7f8fc] overflow-hidden">
      <Sidebar />

      <div className="flex-1 flex flex-col min-w-0 overflow-hidden lg:pl-[72px] pt-14 lg:pt-0">
        {/* ── Top bar ───────────────────────────────────────────────── */}
        <div className="flex items-center justify-between px-4 py-3 bg-white border-b border-slate-100 flex-shrink-0 gap-3 flex-wrap">
          {/* Left: nav + title */}
          <div className="flex items-center gap-2">
            <button
              onClick={() => navigate(-1)}
              disabled={selectedDate <= minDate}
              className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-400 hover:text-slate-700 transition text-lg leading-none disabled:opacity-30"
            >‹</button>
            <div>
              <h1 className="text-sm font-semibold text-slate-800 leading-tight">{headerLabel()}</h1>
              {viewMode === "day" && <p className="text-xs text-slate-400">{fmtLongDate(selectedDate)}</p>}
            </div>
            <button
              onClick={() => navigate(1)}
              disabled={selectedDate >= maxDate}
              className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-400 hover:text-slate-700 transition text-lg leading-none disabled:opacity-30"
            >›</button>
            {selectedDate !== today && (
              <button
                onClick={() => setSelectedDate(today)}
                className="text-xs px-2.5 py-1 rounded-lg bg-slate-100 text-cyan-600 hover:bg-cyan-50 transition"
              >Today</button>
            )}
          </div>

          {/* Center: View toggle */}
          <div className="flex items-center bg-slate-100 rounded-xl p-1 gap-0.5">
            {(["day", "week", "month"] as ViewMode[]).map((v) => (
              <button
                key={v}
                onClick={() => setViewMode(v)}
                className={`px-3 py-1 rounded-lg text-xs font-medium transition capitalize ${viewMode === v ? "bg-white text-slate-800 shadow-sm" : "text-slate-500 hover:text-slate-700"}`}
              >{v}</button>
            ))}
          </div>

          {/* Right: date picker + actions */}
          <div className="flex items-center gap-2">
            {viewMode === "day" && (
              <input
                type="date"
                value={selectedDate}
                min={minDate}
                max={maxDate}
                onChange={(e) => setSelectedDate(e.target.value)}
                className="text-sm border border-slate-200 rounded-lg px-2 py-1.5 text-slate-600 outline-none focus:ring-2 focus:ring-cyan-300 bg-white"
              />
            )}
            {/* Mobile: stats toggle */}
            <button
              onClick={() => setShowRightPanel(!showRightPanel)}
              className="lg:hidden p-2 rounded-xl border border-slate-200 text-slate-500 hover:bg-slate-50"
              title="Toggle stats"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
              </svg>
            </button>
            <button
              onClick={() => setIsBookOpen(true)}
              className="flex items-center gap-1.5 bg-cyan-500 text-white px-3 py-2 rounded-xl text-sm font-medium hover:bg-cyan-600 transition shadow-sm flex-shrink-0"
            >
              <span className="text-base leading-none font-bold">+</span>
              <span className="hidden sm:inline">New Appointment</span>
            </button>
          </div>
        </div>

        {/* ── Body ─────────────────────────────────────────────────── */}
        <div className="flex flex-1 overflow-hidden">
          <div className="flex-1 flex flex-col overflow-hidden">
            {viewMode === "day" && renderDayView()}
            {viewMode === "week" && renderWeekView()}
            {viewMode === "month" && renderMonthView()}
          </div>

          {/* Right panel: always visible on lg, toggleable on mobile */}
          <div className={`${showRightPanel ? "block" : "hidden"} lg:block flex-shrink-0`}>
            {renderRightPanel()}
          </div>
        </div>
      </div>

      {/* Mobile stats overlay backdrop */}
      {showRightPanel && (
        <div className="lg:hidden fixed inset-0 z-30 bg-black/20" onClick={() => setShowRightPanel(false)} />
      )}

      <BookAppointmentModal
        isOpen={isBookOpen}
        onClose={() => setIsBookOpen(false)}
        onSuccess={fetchData}
        prefillDate={selectedDate}
      />
    </div>
  );
};

export default AppointmentCalendarPage;
