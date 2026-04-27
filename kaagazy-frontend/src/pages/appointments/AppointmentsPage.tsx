import React, { useState, useEffect, useCallback, useMemo } from "react";
import { useSearchParams, useNavigate } from "react-router-dom";
import { toast } from "react-toastify";
import Sidebar from "../../components/Sidebar";
import { AppointmentAPI } from "../../services/appointment.service";
import type { AppointmentListItem, AppointmentSlot } from "../../services/appointment.service";
import { DoctorAPI } from "../../services/doctor.service";
import type { DoctorListItem } from "../../services/doctor.service";
import { PatientAPI } from "../../services/patient.service";
import type { PatientDbRecord } from "../../schemas/patient.schema";
import { AppointmentCard } from "../../components/appointments/AppointmentCard";
import { BookAppointmentModal } from "../../components/appointments/BookAppointmentModal";

// ── Helpers ───────────────────────────────────────────────────────────────────
const toDateStr = (d: Date) => d.toISOString().slice(0, 10);
// Parse YYYY-MM-DD as UTC midnight so the API receives the date the user selected
const toISOParam = (s: string) => new Date(s).toISOString();

// ── Mini Calendar ─────────────────────────────────────────────────────────────
const MiniCalendar: React.FC<{
  selected: string;
  onSelect: (d: string) => void;
}> = ({ selected, onSelect }) => {
  const [viewDate, setViewDate] = useState(() => {
    const d = new Date(selected + "T00:00:00");
    return new Date(d.getFullYear(), d.getMonth(), 1);
  });

  const year = viewDate.getFullYear();
  const month = viewDate.getMonth();
  const today = toDateStr(new Date());

  const firstDow = new Date(year, month, 1).getDay();
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const cells: (number | null)[] = [
    ...Array(firstDow).fill(null),
    ...Array.from({ length: daysInMonth }, (_, i) => i + 1),
  ];

  const pad = (n: number) => String(n).padStart(2, "0");

  return (
    <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-4 select-none">
      {/* Header */}
      <div className="flex items-center justify-between mb-3">
        <button
          onClick={() => setViewDate(new Date(year, month - 1, 1))}
          className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition text-base leading-none"
        >
          ‹
        </button>
        <span className="text-sm font-semibold text-slate-700">
          {viewDate.toLocaleString("default", { month: "long" })} {year}
        </span>
        <button
          onClick={() => setViewDate(new Date(year, month + 1, 1))}
          className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition text-base leading-none"
        >
          ›
        </button>
      </div>

      {/* Day names */}
      <div className="grid grid-cols-7 mb-1">
        {["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"].map((d) => (
          <div key={d} className="text-center text-[10px] font-medium text-slate-400 py-1">
            {d}
          </div>
        ))}
      </div>

      {/* Days */}
      <div className="grid grid-cols-7 gap-y-0.5">
        {cells.map((day, i) => {
          if (!day) return <div key={i} />;
          const dateStr = `${year}-${pad(month + 1)}-${pad(day)}`;
          const isSel = dateStr === selected;
          const isTod = dateStr === today;
          return (
            <button
              key={i}
              onClick={() => onSelect(dateStr)}
              className={`h-7 w-7 mx-auto flex items-center justify-center rounded-full text-xs transition font-medium ${
                isSel
                  ? "bg-cyan-500 text-white shadow-sm"
                  : isTod
                  ? "bg-cyan-50 text-cyan-600 ring-1 ring-cyan-300"
                  : "text-slate-700 hover:bg-slate-100"
              }`}
            >
              {day}
            </button>
          );
        })}
      </div>
    </div>
  );
};

// ── Stat chip ─────────────────────────────────────────────────────────────────
const StatChip: React.FC<{ label: string; value: number; color: string }> = ({
  label,
  value,
  color,
}) => (
  <div className={`flex items-center gap-2 px-4 py-2.5 rounded-2xl border ${color} bg-white shadow-sm`}>
    <span className="text-lg font-bold">{value}</span>
    <span className="text-xs font-medium opacity-80">{label}</span>
  </div>
);

// ── Page ──────────────────────────────────────────────────────────────────────
type Tab = "all" | "today" | "upcoming" | "past";

const AppointmentsPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();

  const todayStr = toDateStr(new Date());
  const [date, setDate] = useState(searchParams.get("date") ?? todayStr);
  const [doctorFilter, setDoctorFilter] = useState(searchParams.get("doctor_id") ?? "");
  const [tab, setTab] = useState<Tab>("all");
  const [search, setSearch] = useState("");
  const [appointments, setAppointments] = useState<AppointmentListItem[]>([]);
  const [slots, setSlots] = useState<AppointmentSlot[]>([]);
  const [doctors, setDoctors] = useState<DoctorListItem[]>([]);
  const [patients, setPatients] = useState<PatientDbRecord[]>([]);
  const [loading, setLoading] = useState(false);
  const [isBookOpen, setIsBookOpen] = useState(false);

  // Sync URL params
  useEffect(() => {
    const p: Record<string, string> = { date };
    if (doctorFilter) p.doctor_id = doctorFilter;
    setSearchParams(p, { replace: true });
  }, [date, doctorFilter, setSearchParams]);

  useEffect(() => {
    DoctorAPI.list({ is_active: true }).then(setDoctors).catch(() => {});
    PatientAPI.getAll().then(setPatients).catch(() => {});
  }, []);

  const fetchAppointments = useCallback(async () => {
    setLoading(true);
    try {
      const [data, slotData] = await Promise.all([
        AppointmentAPI.list({
          date: toISOParam(date),
          ...(doctorFilter ? { doctor_id: doctorFilter } : {}),
        }),
        AppointmentAPI.listSlots({ date: toISOParam(date) }),
      ]);
      setAppointments(data);
      setSlots(slotData);
    } catch (e: any) {
      toast.error(e.message || "Failed to load appointments");
    } finally {
      setLoading(false);
    }
  }, [date, doctorFilter]);

  useEffect(() => { fetchAppointments(); }, [fetchAppointments]);

  const doctorNameMap = useMemo(() => {
    const m: Record<string, string> = {};
    doctors.forEach((d) => { m[d.doctor_id] = d.name; });
    return m;
  }, [doctors]);

  const patientMap = useMemo(() => {
    const m: Record<string, { name: string; display_id?: string }> = {};
    patients.forEach((p) => {
      if (p.patient_id) m[p.patient_id] = { name: p.name ?? `${p.first_name} ${p.last_name}`, display_id: p.display_id };
    });
    return m;
  }, [patients]);

  const slotMap = useMemo(() => {
    const m: Record<string, AppointmentSlot> = {};
    slots.forEach((s) => { m[s.slot_id] = s; });
    return m;
  }, [slots]);

  // Stats
  const stats = useMemo(() => {
    const s = { scheduled: 0, confirmed: 0, in_progress: 0, completed: 0, cancelled: 0, no_show: 0 };
    appointments.forEach((a) => { (s as any)[a.status] = ((s as any)[a.status] ?? 0) + 1; });
    return s;
  }, [appointments]);

  // Tab filter
  const filtered = useMemo(() => {
    let list = appointments;
    if (tab === "today") list = list.filter((a) => toDateStr(new Date(a.created_at)) === todayStr);
    if (tab === "upcoming") list = list.filter((a) => a.status === "scheduled" || a.status === "confirmed");
    if (tab === "past") list = list.filter((a) => a.status === "completed" || a.status === "cancelled" || a.status === "no_show");
    if (search) {
      const q = search.toLowerCase();
      list = list.filter((a) =>
        (doctorNameMap[a.doctor_id] ?? "").toLowerCase().includes(q) ||
        (a.notes ?? "").toLowerCase().includes(q) ||
        a.status.includes(q)
      );
    }
    return list;
  }, [appointments, tab, search, doctorNameMap, todayStr]);

  const TABS: { id: Tab; label: string }[] = [
    { id: "all",      label: "All" },
    { id: "today",    label: "Today" },
    { id: "upcoming", label: "Upcoming" },
    { id: "past",     label: "Past" },
  ];

  return (
    <div className="flex h-screen bg-[#f7f8fc] overflow-hidden">
      <Sidebar />

      <div className="flex-1 overflow-y-auto min-w-0 lg:pl-[72px] pt-14 lg:pt-0">
        {/* ── Page header ──────────────────────────────────────────── */}
        <div className="px-6 pt-6 pb-0">
          <div className="flex items-center justify-between mb-4 gap-4 flex-wrap">
            <div>
              <h1 className="text-xl font-bold text-slate-800">Appointments</h1>
              <p className="text-sm text-slate-400 mt-0.5">
                {appointments.length} appointment{appointments.length !== 1 ? "s" : ""} ·{" "}
                {date === todayStr ? "Today" : date}
              </p>
            </div>
            <div className="flex items-center gap-2 flex-shrink-0">
              <button
                onClick={() => navigate("/appointments/queue")}
                className="flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 text-sm text-slate-600 hover:bg-white transition shadow-sm bg-white"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
                Queue
              </button>
              <button
                onClick={() => navigate("/appointments/calendar")}
                className="flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 text-sm text-slate-600 hover:bg-white transition shadow-sm bg-white"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
                </svg>
                Calendar
              </button>
              <button
                onClick={() => setIsBookOpen(true)}
                className="flex items-center gap-1.5 bg-cyan-500 text-white px-4 py-2 rounded-xl text-sm font-medium hover:bg-cyan-600 transition shadow-sm"
              >
                <span className="text-base leading-none font-bold">+</span>
                Book Appointment
              </button>
            </div>
          </div>

          {/* Stats bar */}
          {appointments.length > 0 && (
            <div className="flex flex-wrap gap-2 mb-5">
              <StatChip label="Scheduled"   value={stats.scheduled}   color="text-blue-600 border-blue-100" />
              <StatChip label="Confirmed"   value={stats.confirmed}   color="text-cyan-600 border-cyan-100" />
              <StatChip label="In Progress" value={stats.in_progress} color="text-amber-600 border-amber-100" />
              <StatChip label="Completed"   value={stats.completed}   color="text-green-600 border-green-100" />
              {stats.cancelled > 0 && (
                <StatChip label="Cancelled" value={stats.cancelled} color="text-slate-500 border-slate-200" />
              )}
              {stats.no_show > 0 && (
                <StatChip label="No Show" value={stats.no_show} color="text-red-500 border-red-100" />
              )}
            </div>
          )}
        </div>

        {/* ── Two-column layout ────────────────────────────────────── */}
        <div className="px-6 pb-6 flex gap-5 items-start">
          {/* Left: mini calendar + doctor filter */}
          <div className="w-56 flex-shrink-0 space-y-4 hidden lg:block">
            <MiniCalendar
              selected={date}
              onSelect={(d) => { setDate(d); setTab("all"); }}
            />

            {/* Quick navigation */}
            <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-3 space-y-1">
              <p className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider px-2 mb-2">
                Quick Jump
              </p>
              {[
                { label: "Yesterday",  delta: -1 },
                { label: "Today",      delta:  0 },
                { label: "Tomorrow",   delta:  1 },
              ].map(({ label, delta }) => {
                const d = new Date();
                d.setDate(d.getDate() + delta);
                const ds = toDateStr(d);
                return (
                  <button
                    key={label}
                    onClick={() => setDate(ds)}
                    className={`w-full text-left px-3 py-1.5 rounded-xl text-xs transition font-medium ${
                      date === ds
                        ? "bg-cyan-50 text-cyan-700"
                        : "text-slate-600 hover:bg-slate-50"
                    }`}
                  >
                    {label}
                  </button>
                );
              })}
            </div>

            {/* Doctor filter */}
            {doctors.length > 0 && (
              <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-3">
                <p className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider px-2 mb-2">
                  Filter by Doctor
                </p>
                <div className="space-y-1">
                  <button
                    onClick={() => setDoctorFilter("")}
                    className={`w-full text-left px-3 py-1.5 rounded-xl text-xs font-medium transition ${
                      !doctorFilter ? "bg-cyan-50 text-cyan-700" : "text-slate-600 hover:bg-slate-50"
                    }`}
                  >
                    All Doctors
                  </button>
                  {doctors.map((d) => (
                    <button
                      key={d.doctor_id}
                      onClick={() => setDoctorFilter(d.doctor_id)}
                      className={`w-full text-left px-3 py-1.5 rounded-xl text-xs font-medium transition truncate ${
                        doctorFilter === d.doctor_id
                          ? "bg-cyan-50 text-cyan-700"
                          : "text-slate-600 hover:bg-slate-50"
                      }`}
                    >
                      {d.name}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Right: search + tabs + list */}
          <div className="flex-1 min-w-0 space-y-4">
            {/* Search */}
            <div className="flex gap-2">
              <div className="flex-1 relative">
                <svg
                  className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                >
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                </svg>
                <input
                  type="text"
                  placeholder="Search by doctor, notes, or status…"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  className="w-full pl-9 pr-4 py-2.5 rounded-xl border border-slate-200 text-sm bg-white text-slate-700 outline-none focus:ring-2 focus:ring-cyan-300 shadow-sm"
                />
              </div>
              {/* Mobile date picker */}
              <input
                type="date"
                value={date}
                onChange={(e) => setDate(e.target.value)}
                className="lg:hidden text-sm border border-slate-200 rounded-xl px-3 py-2.5 text-slate-600 outline-none bg-white shadow-sm"
              />
            </div>

            {/* Tabs */}
            <div className="flex gap-1 bg-white border border-slate-100 rounded-xl p-1 shadow-sm w-fit">
              {TABS.map((t) => (
                <button
                  key={t.id}
                  onClick={() => setTab(t.id)}
                  className={`px-4 py-1.5 rounded-lg text-sm font-medium transition ${
                    tab === t.id
                      ? "bg-cyan-500 text-white shadow-sm"
                      : "text-slate-500 hover:text-slate-700 hover:bg-slate-50"
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>

            {/* List */}
            {loading ? (
              <div className="space-y-3">
                {[1, 2, 3].map((i) => (
                  <div key={i} className="h-20 rounded-2xl bg-slate-100 animate-pulse" />
                ))}
              </div>
            ) : filtered.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-16 text-slate-400 gap-3">
                <svg className="w-10 h-10 opacity-30" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
                </svg>
                <p className="text-sm">
                  {search
                    ? "No appointments match your search."
                    : `No ${tab === "all" ? "" : tab + " "}appointments for ${date === todayStr ? "today" : date}.`}
                </p>
                {tab === "all" && !search && (
                  <button
                    onClick={() => setIsBookOpen(true)}
                    className="text-sm text-cyan-600 hover:underline"
                  >
                    + Book one now
                  </button>
                )}
              </div>
            ) : (
              <div className="space-y-3">
                {filtered.map((appt) => (
                  <AppointmentCard
                    key={appt.appointment_id}
                    appointment={{
                      ...appt,
                      doctor_name: doctorNameMap[appt.doctor_id] ?? undefined,
                      patient_name: patientMap[appt.patient_id]?.name,
                      patient_display_id: patientMap[appt.patient_id]?.display_id,
                      slot_start: slotMap[appt.slot_id]?.start_time,
                      slot_end: slotMap[appt.slot_id]?.end_time,
                    }}
                    userRole="receptionist"
                    onRefresh={fetchAppointments}
                  />
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      <BookAppointmentModal
        isOpen={isBookOpen}
        onClose={() => setIsBookOpen(false)}
        onSuccess={fetchAppointments}
        prefillDate={date}
        prefillDoctorId={doctorFilter}
      />
    </div>
  );
};

export default AppointmentsPage;
