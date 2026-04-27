// Doctor Management Page — Admin-only list view of all clinic doctors.
// Fetches doctors and stats from DoctorAPI (mock in Phase 1; replace with real calls when backend is live).
// Supports search, department/status filtering, stat-bar quick filters, CSV export, and status changes.

import React, { useState, useEffect, useRef, useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "react-toastify";
import Sidebar from "../../components/Sidebar";
import {
  DoctorCard,
  DoctorStatsBar,
  DoctorSearchBar,
} from "../../components/doctors";
import { useAddDoctor } from "../../contexts/AddDoctorContext";
import { DoctorAPI } from "../../services/doctor.service";
import type { DoctorListItem } from "../../services/doctor.service";
import { OnboardingAPI } from "../../services/onboarding.service";
import type { Doctor, DoctorStats, DoctorStatus } from "../../schemas/doctor.schema";

// ── Shape adapter ─────────────────────────────────────────────────────────────
// Converts the backend's snake_case DoctorListItem into the frontend's Doctor type.
function toDoctorViewModel(item: DoctorListItem): Doctor {
  const days = item.availability_schedules
    ?.map((s) => ["Sun","Mon","Tue","Wed","Thu","Fri","Sat"][s.day_of_week] ?? "")
    .filter(Boolean)
    .join(", ") ?? "";
  const firstSlot = item.availability_schedules?.[0];
  const time = firstSlot ? `${firstSlot.start_time} - ${firstSlot.end_time}` : "";

  return {
    userId:          item.doctor_id,
    firstName:       item.name.split(" ")[0] ?? item.name,
    lastName:        item.name.split(" ").slice(1).join(" "),
    email:           "",
    phone:           undefined,
    specialty:       item.specialization,
    department:      item.department,
    qualification:   item.qualifications ?? "",
    experienceYears: item.experience_years ?? 0,
    scheduleDays:    days,
    scheduleTime:    time,
    room:            item.room_location ?? "",
    consultationFee: item.consultation_fee ?? 0,
    rating:          0,
    totalPatients:   0,
    status:          (item.status as Doctor["status"]) ?? "off",
    todayPatients:   { total: 0, completed: 0, upcoming: 0 },
    isActive:        item.is_active,
  };
}
import type { StatFilterKey } from "../../components/doctors/DoctorStatsBar";

// ── CSV export helper ─────────────────────────────────────────────────────────
// Builds a CSV blob from the currently filtered doctor list and triggers a download.
function exportDoctorsToCSV(doctors: Doctor[]) {
  const headers = [
    "Name", "Specialty", "Department", "Email", "Phone",
    "Experience (yrs)", "Schedule Days", "Schedule Time",
    "Room", "Fee (₹)", "Rating", "Total Patients", "Status",
  ];
  const rows = doctors.map((d) => [
    `Dr. ${d.firstName} ${d.lastName}`,
    d.specialty, d.department, d.email, d.phone ?? "",
    d.experienceYears, d.scheduleDays, d.scheduleTime,
    d.room, d.consultationFee, d.rating, d.totalPatients, d.status,
  ]);
  const csv =
    [headers, ...rows]
      .map((row) => row.map((cell) => `"${String(cell).replace(/"/g, '""')}"`).join(","))
      .join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "doctors.csv";
  a.click();
  URL.revokeObjectURL(url);
}

// ── Card skeleton — loading placeholder matching DoctorCard dimensions ────────
const CardSkeleton: React.FC = () => (
  <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-5 animate-pulse">
    <div className="flex items-start gap-3 mb-4">
      <div className="w-11 h-11 rounded-full bg-slate-200" />
      <div className="flex-1 space-y-2 pt-0.5">
        <div className="h-3.5 w-32 bg-slate-200 rounded" />
        <div className="h-3 w-20 bg-slate-100 rounded" />
        <div className="h-5 w-16 bg-slate-100 rounded-full" />
      </div>
    </div>
    <div className="h-7 w-24 bg-slate-100 rounded-lg mb-4" />
    <div className="h-14 bg-slate-100 rounded-xl mb-4" />
    <div className="space-y-2 mb-4">
      <div className="h-3 w-full bg-slate-100 rounded" />
      <div className="h-3 w-4/5 bg-slate-100 rounded" />
      <div className="h-3 w-3/5 bg-slate-100 rounded" />
    </div>
    <div className="flex justify-between border-t border-slate-100 pt-3 mb-4">
      <div className="h-8 w-14 bg-slate-100 rounded" />
      <div className="h-8 w-14 bg-slate-100 rounded" />
      <div className="h-8 w-14 bg-slate-100 rounded" />
    </div>
    <div className="flex gap-2">
      <div className="flex-1 h-9 bg-slate-100 rounded-lg" />
      <div className="flex-1 h-9 bg-slate-100 rounded-lg" />
    </div>
  </div>
);

// ── Main Page ─────────────────────────────────────────────────────────────────

const DoctorManagementPage: React.FC = () => {
  const { openAddDoctorModal } = useAddDoctor();

  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [stats, setStats] = useState<DoctorStats | null>(null);
  const [loadingDoctors, setLoadingDoctors] = useState(true);
  const [loadingStats, setLoadingStats] = useState(true);

  const navigate = useNavigate();
  const [activeStatFilter, setActiveStatFilter] = useState<StatFilterKey>(null);

  const [searchQuery, setSearchQuery] = useState("");
  const [departmentFilter, setDepartmentFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");

  // Prevents double-fetch in React Strict Mode, which mounts components twice in development.
  const hasFetchedRef = useRef(false);

  // ── Data fetching ───────────────────────────────────────────────────────────

  const fetchDoctors = async () => {
    setLoadingDoctors(true);
    try {
      const data = await DoctorAPI.getAll();
      setDoctors(data.map(toDoctorViewModel));
    } catch (err) {
      toast.error("Failed to load doctors");
    } finally {
      setLoadingDoctors(false);
    }
  };

  const fetchStats = async () => {
    setLoadingStats(true);
    try {
      const data = await DoctorAPI.getStats();
      setStats(data);
    } catch (err) {
      // Stats failure is non-blocking; the cards still load independently.
    } finally {
      setLoadingStats(false);
    }
  };

  useEffect(() => {
    if (hasFetchedRef.current) return;
    hasFetchedRef.current = true;

    const init = async () => {
      try {
        // Admin gate — only Admins can manage doctors; all other roles go to dashboard.
        const { role } = await OnboardingAPI.getMe();
        if (role !== "Admin") {
          navigate("/dashboard", { replace: true });
          return;
        }
      } catch {
        navigate("/dashboard", { replace: true });
        return;
      }
      fetchDoctors();
      fetchStats();
    };

    init();
  }, []);

  // Re-fetch when AddDoctorModal or EditDoctorModal reports a successful save.
  // Custom events are used to avoid prop drilling through the context/modal hierarchy.
  useEffect(() => {
    const handler = () => { fetchDoctors(); fetchStats(); };
    window.addEventListener("doctorCreated", handler);
    window.addEventListener("doctorUpdated", handler);
    return () => {
      window.removeEventListener("doctorCreated", handler);
      window.removeEventListener("doctorUpdated", handler);
    };
  }, []);

  // ── Filtering ───────────────────────────────────────────────────────────────

  // Derive department dropdown options from the loaded list rather than hardcoding,
  // so it always reflects the actual departments in the clinic.
  const departmentOptions = useMemo(
    () => Array.from(new Set(doctors.map((d) => d.department))).sort(),
    [doctors]
  );

  const filteredDoctors = useMemo(() => {
    const q = searchQuery.toLowerCase();
    return doctors.filter((d) => {
      const matchesSearch =
        !q ||
        `${d.firstName} ${d.lastName}`.toLowerCase().includes(q) ||
        d.specialty.toLowerCase().includes(q) ||
        d.department.toLowerCase().includes(q);
      const matchesDept =
        departmentFilter === "all" || d.department === departmentFilter;
      const matchesStatus =
        statusFilter === "all" || d.status === statusFilter;
      return matchesSearch && matchesDept && matchesStatus;
    });
  }, [doctors, searchQuery, departmentFilter, statusFilter]);

  // ── Handlers ────────────────────────────────────────────────────────────────

  // Optimistic local update — mutates UI state immediately without waiting for the server.
  // Replace with: await DoctorAPI.updateStatus(doctorId, status) + refetch stats when backend is ready.
  const handleStatusChange = (doctorId: string, status: DoctorStatus) => {
    setDoctors((prev) =>
      prev.map((d) => (d.userId === doctorId ? { ...d, status } : d))
    );
  };

  // Removes the doctor from the local list immediately.
  // Replace with: await DoctorAPI.deactivate(doctorId) (soft delete) + refetch stats when backend is ready.
  const handleDeactivate = (doctorId: string) => {
    setDoctors((prev) => prev.filter((d) => d.userId !== doctorId));
    toast.success("Doctor deactivated");
  };

  // Navigates to the Roster page with the doctor pre-highlighted via query param.
  const handleScheduleClick = (doctorId: string) => {
    navigate(`/roster?doctorId=${doctorId}`);
  };

  const handleProfileClick = (_doctorId: string) => {
    // Profile modal is opened inside DoctorCard itself — no page-level action needed.
  };

  // ── Stat filter handlers ─────────────────────────────────────────────────────

  const handleTotalDoctorsClick = () => {
    setActiveStatFilter((prev) => (prev === "total" ? null : "total"));
    setStatusFilter("all");
    setDepartmentFilter("all");
    setSearchQuery("");
  };

  const handleActiveTodayClick = () => {
    setActiveStatFilter((prev) => (prev === "active" ? null : "active"));
    setStatusFilter((prev) => (prev === "present" ? "all" : "present"));
    setDepartmentFilter("all");
  };

  const handleDepartmentsClick = () => {
    setActiveStatFilter((prev) => (prev === "departments" ? null : "departments"));
    setStatusFilter("all");
    setSearchQuery("");
    // Triggers the grouped-by-department view below; department filter stays open as visual cue.
  };

  const handlePatientsTodayClick = () => {
    navigate("/roster");
  };

  return (
    <div className="flex min-h-screen bg-slate-50">
      <Sidebar />

      <main className="flex-1 lg:pl-[72px] flex flex-col min-h-screen">
        <div className="flex-1 px-6 py-8 max-w-[1400px] mx-auto w-full">

          {/* ── Page header ─────────────────────────────────────────────── */}
          <div className="flex items-start justify-between gap-4 mb-6">
            <div>
              <h1 className="text-2xl font-bold text-slate-900">Doctor Management</h1>
              <p className="text-sm text-slate-500 mt-1">
                View and manage all doctors and their schedules
              </p>
            </div>
            <div className="flex items-center gap-3 flex-shrink-0">
              {/* Export — downloads filtered doctors as a CSV file */}
              <button
                onClick={() => exportDoctorsToCSV(filteredDoctors)}
                disabled={loadingDoctors || filteredDoctors.length === 0}
                className="flex items-center gap-2 px-4 py-2.5 text-sm font-medium rounded-xl border border-slate-200 text-slate-600 bg-white hover:bg-slate-50 transition-colors disabled:opacity-50"
              >
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                  <polyline points="7 10 12 15 17 10"/>
                  <line x1="12" x2="12" y1="15" y2="3"/>
                </svg>
                Export
              </button>

              {/* Add Doctor — opens AddDoctorModal via context */}
              <button
                onClick={openAddDoctorModal}
                className="flex items-center gap-2 px-4 py-2.5 text-sm font-semibold rounded-xl bg-indigo-600 text-white hover:bg-indigo-700 active:bg-indigo-800 transition-colors shadow-sm"
              >
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M5 12h14"/><path d="M12 5v14"/>
                </svg>
                Add Doctor
              </button>
            </div>
          </div>

          {/* ── Stats bar — clickable tiles that act as quick filters ────── */}
          <div className="mb-6">
            <DoctorStatsBar
              stats={stats}
              loading={loadingStats}
              activeFilter={activeStatFilter}
              onTotalDoctorsClick={handleTotalDoctorsClick}
              onActiveTodayClick={handleActiveTodayClick}
              onDepartmentsClick={handleDepartmentsClick}
              onPatientsTodayClick={handlePatientsTodayClick}
            />
          </div>

          {/* ── Search + Filters ─────────────────────────────────────────── */}
          <div className="mb-6">
            <DoctorSearchBar
              searchQuery={searchQuery}
              onSearchChange={setSearchQuery}
              departmentFilter={departmentFilter}
              onDepartmentChange={setDepartmentFilter}
              statusFilter={statusFilter}
              onStatusChange={setStatusFilter}
              departmentOptions={departmentOptions}
            />
          </div>

          {/* ── Doctor grid ─────────────────────────────────────────────── */}
          {loadingDoctors ? (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
              {Array.from({ length: 6 }).map((_, i) => (
                <CardSkeleton key={i} />
              ))}
            </div>
          ) : filteredDoctors.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-24 text-center">
              <svg
                width="48" height="48"
                viewBox="0 0 24 24" fill="none" stroke="currentColor"
                strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"
                className="text-slate-300 mb-4"
              >
                <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>
                <circle cx="9" cy="7" r="4"/>
                <path d="M23 21v-2a4 4 0 0 0-3-3.87"/>
                <path d="M16 3.13a4 4 0 0 1 0 7.75"/>
              </svg>
              <p className="text-slate-500 font-medium">No doctors found</p>
              <p className="text-slate-400 text-sm mt-1">
                {searchQuery || departmentFilter !== "all" || statusFilter !== "all"
                  ? "Try adjusting your search or filters"
                  : "Add your first doctor to get started"}
              </p>
              {!searchQuery && departmentFilter === "all" && statusFilter === "all" && (
                <button
                  onClick={openAddDoctorModal}
                  className="mt-5 px-5 py-2.5 text-sm font-semibold rounded-xl bg-indigo-600 text-white hover:bg-indigo-700 transition-colors"
                >
                  + Add Doctor
                </button>
              )}
            </div>
          ) : activeStatFilter === "departments" ? (
            // Grouped-by-department view — activated when the Departments stat tile is clicked.
            <div className="flex flex-col gap-8">
              {departmentOptions.map((dept) => {
                const deptDoctors = filteredDoctors.filter((d) => d.department === dept);
                if (deptDoctors.length === 0) return null;
                return (
                  <div key={dept}>
                    <div className="flex items-center gap-3 mb-4">
                      <span className="text-sm font-semibold text-slate-700">{dept}</span>
                      <span className="text-xs text-slate-400 bg-slate-100 px-2 py-0.5 rounded-full">{deptDoctors.length} doctor{deptDoctors.length > 1 ? "s" : ""}</span>
                      <div className="flex-1 h-px bg-slate-100" />
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
                      {deptDoctors.map((doctor) => (
                        <DoctorCard
                          key={doctor.userId}
                          doctor={doctor}
                          onStatusChange={handleStatusChange}
                          onDeactivate={handleDeactivate}
                          onScheduleClick={handleScheduleClick}
                          onProfileClick={handleProfileClick}
                        />
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
              {filteredDoctors.map((doctor) => (
                <DoctorCard
                  key={doctor.userId}
                  doctor={doctor}
                  onStatusChange={handleStatusChange}
                  onDeactivate={handleDeactivate}
                  onScheduleClick={handleScheduleClick}
                  onProfileClick={handleProfileClick}
                />
              ))}
            </div>
          )}

          {/* Result count */}
          {!loadingDoctors && filteredDoctors.length > 0 && (
            <p className="text-xs text-slate-400 mt-5 text-center">
              Showing {filteredDoctors.length} of {doctors.length} doctors
            </p>
          )}
        </div>
      </main>
    </div>
  );
};

export default DoctorManagementPage;
